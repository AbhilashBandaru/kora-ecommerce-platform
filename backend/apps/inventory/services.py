from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from apps.catalog.models import ProductVariant
from .models import Inventory, InventoryTransaction, StockReservation


class InsufficientStockError(Exception):
    pass


def ensure_inventory(variant: ProductVariant) -> Inventory:
    inv, _ = Inventory.objects.get_or_create(
        variant=variant, defaults={"quantity_on_hand": 0, "quantity_reserved": 0}
    )
    return inv


@transaction.atomic
def reserve_stock_for_order(order_number: str, items: list[tuple[ProductVariant, int]], ttl_minutes: int = 30):
    """Atomically reserve stock using row-level locks to prevent overselling."""
    expires_at = timezone.now() + timedelta(minutes=ttl_minutes)
    reservations = []
    for variant, qty in items:
        inv = (
            Inventory.objects.select_for_update()
            .filter(variant=variant)
            .first()
        )
        if inv is None:
            inv = Inventory.objects.create(variant=variant, quantity_on_hand=0)
            inv = Inventory.objects.select_for_update().get(pk=inv.pk)

        if not inv.allow_backorder and inv.quantity_available < qty:
            raise InsufficientStockError(
                f"Only {inv.quantity_available} unit(s) left for {variant.product.name} ({variant.name})."
            )
        inv.quantity_reserved += qty
        inv.save(update_fields=["quantity_reserved", "updated_at"])

        res = StockReservation.objects.create(
            inventory=inv,
            order_number=order_number,
            quantity=qty,
            status=StockReservation.Status.ACTIVE,
            expires_at=expires_at,
        )
        InventoryTransaction.objects.create(
            inventory=inv,
            quantity_delta=-qty,
            balance_after=inv.quantity_available,
            reason=InventoryTransaction.Reason.ORDER_RESERVE,
            reference=order_number,
            note=f"Reserved {qty} unit(s) for {order_number}",
        )
        reservations.append(res)
    return reservations


@transaction.atomic
def commit_order_stock(order, actor=None):
    """Deduct reserved stock from on-hand inventory when an order is confirmed/paid."""
    if order.inventory_committed:
        return
    active_reservations = list(
        StockReservation.objects.select_for_update()
        .select_related("inventory")
        .filter(order_number=order.order_number, status=StockReservation.Status.ACTIVE)
    )
    if active_reservations:
        for res in active_reservations:
            inv = Inventory.objects.select_for_update().get(pk=res.inventory_id)
            inv.quantity_reserved = max(0, inv.quantity_reserved - res.quantity)
            inv.quantity_on_hand = max(0, inv.quantity_on_hand - res.quantity)
            inv.save(update_fields=["quantity_reserved", "quantity_on_hand", "updated_at"])

            res.status = StockReservation.Status.COMMITTED
            res.save(update_fields=["status", "updated_at"])

            InventoryTransaction.objects.create(
                inventory=inv,
                quantity_delta=0,
                balance_after=inv.quantity_available,
                reason=InventoryTransaction.Reason.ORDER_COMMIT,
                reference=order.order_number,
                note=f"Committed {res.quantity} unit(s) for {order.order_number}",
                actor=actor,
            )
    else:
        for item in order.items.select_related("variant"):
            if not item.variant:
                continue
            inv = Inventory.objects.select_for_update().filter(variant=item.variant).first()
            if inv:
                inv.quantity_on_hand = max(0, inv.quantity_on_hand - item.quantity)
                inv.save(update_fields=["quantity_on_hand", "updated_at"])
                InventoryTransaction.objects.create(
                    inventory=inv,
                    quantity_delta=-item.quantity,
                    balance_after=inv.quantity_available,
                    reason=InventoryTransaction.Reason.ORDER_COMMIT,
                    reference=order.order_number,
                    note=f"Direct deduction for {order.order_number}",
                    actor=actor,
                )

    order.inventory_committed = True
    order.save(update_fields=["inventory_committed", "updated_at"])


@transaction.atomic
def release_or_restock_order(order, reason: str = InventoryTransaction.Reason.ORDER_CANCEL, actor=None):
    """Release active reservations or restock committed inventory on cancellation/return."""
    active_reservations = list(
        StockReservation.objects.select_for_update()
        .filter(order_number=order.order_number, status=StockReservation.Status.ACTIVE)
    )
    if active_reservations:
        for res in active_reservations:
            inv = Inventory.objects.select_for_update().get(pk=res.inventory_id)
            inv.quantity_reserved = max(0, inv.quantity_reserved - res.quantity)
            inv.save(update_fields=["quantity_reserved", "updated_at"])
            res.status = StockReservation.Status.RELEASED
            res.save(update_fields=["status", "updated_at"])
            InventoryTransaction.objects.create(
                inventory=inv,
                quantity_delta=res.quantity,
                balance_after=inv.quantity_available,
                reason=InventoryTransaction.Reason.ORDER_RELEASE,
                reference=order.order_number,
                note=f"Released reservation for {order.order_number}",
                actor=actor,
            )
    elif order.inventory_committed:
        for item in order.items.select_related("variant"):
            if not item.variant:
                continue
            inv = Inventory.objects.select_for_update().filter(variant=item.variant).first()
            if inv:
                inv.quantity_on_hand += item.quantity
                inv.save(update_fields=["quantity_on_hand", "updated_at"])
                InventoryTransaction.objects.create(
                    inventory=inv,
                    quantity_delta=item.quantity,
                    balance_after=inv.quantity_available,
                    reason=reason,
                    reference=order.order_number,
                    note=f"Restocked {item.quantity} unit(s) from {order.order_number}",
                    actor=actor,
                )
        order.inventory_committed = False
        order.save(update_fields=["inventory_committed", "updated_at"])


@transaction.atomic
def adjust_inventory(
    *,
    inventory: Inventory,
    new_quantity: int,
    reason: str = InventoryTransaction.Reason.ADJUSTMENT,
    note: str = "",
    actor=None,
) -> Inventory:
    inv = Inventory.objects.select_for_update().get(pk=inventory.pk)
    if new_quantity < 0:
        raise ValueError("Inventory quantity cannot be negative.")
    delta = new_quantity - inv.quantity_on_hand
    inv.quantity_on_hand = new_quantity
    inv.save(update_fields=["quantity_on_hand", "updated_at"])
    InventoryTransaction.objects.create(
        inventory=inv,
        quantity_delta=delta,
        balance_after=inv.quantity_available,
        reason=reason,
        note=note or f"Stock adjusted to {new_quantity}",
        actor=actor,
    )
    return inv


@transaction.atomic
def release_expired_reservations() -> int:
    """Release all expired active stock reservations atomically."""
    now = timezone.now()
    expired = list(
        StockReservation.objects.select_for_update()
        .filter(status=StockReservation.Status.ACTIVE, expires_at__lt=now)
    )
    released_count = 0
    for res in expired:
        inv = Inventory.objects.select_for_update().get(pk=res.inventory_id)
        inv.quantity_reserved = max(0, inv.quantity_reserved - res.quantity)
        inv.save(update_fields=["quantity_reserved", "updated_at"])

        res.status = StockReservation.Status.EXPIRED
        res.save(update_fields=["status", "updated_at"])

        InventoryTransaction.objects.create(
            inventory=inv,
            quantity_delta=res.quantity,
            balance_after=inv.quantity_available,
            reason=InventoryTransaction.Reason.ORDER_RELEASE,
            reference=res.order_number,
            note=f"Expired reservation released for {res.order_number}",
        )
        released_count += 1
    return released_count

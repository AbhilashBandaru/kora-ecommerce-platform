from decimal import Decimal, ROUND_HALF_UP
from django.db import transaction
from django.utils import timezone
from apps.audit.services import log_audit_event
from apps.inventory.services import (
    InsufficientStockError,
    commit_order_stock,
    release_or_restock_order,
    reserve_stock_for_order,
)
from apps.notifications.models import Notification
from apps.notifications.services import notify_user
from apps.promotions.models import Coupon, CouponUsage, StoreConfig
from .models import Order, OrderItem, OrderStatusHistory, Shipment


def money(value: Decimal | int | float | str) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def calculate_cart_pricing(
    *,
    items,
    shipping_method: str = Order.ShippingMethod.STANDARD,
    payment_method: str = Order.PaymentMethod.RAZORPAY,
    coupon_code: str = "",
    user=None,
) -> dict:
    """Server-side authoritative calculation of subtotal, discount, GST, shipping, and total."""
    store = StoreConfig.get_solo()
    subtotal = Decimal("0.00")
    raw_tax_total = Decimal("0.00")
    line_details = []

    for item in items:
        variant = item.variant
        product = variant.product
        qty = item.quantity
        unit_price = money(variant.price)
        line_sub = money(unit_price * qty)
        tax_rate = product.tax_rate if product.tax_rate is not None else store.default_gst_rate
        line_tax = money((line_sub * tax_rate) / Decimal("100"))
        subtotal += line_sub
        raw_tax_total += line_tax
        line_details.append(
            {
                "variant": variant,
                "product": product,
                "quantity": qty,
                "unit_price": unit_price,
                "line_subtotal": line_sub,
                "tax_rate": tax_rate,
                "line_tax": line_tax,
            }
        )

    discount_amount = Decimal("0.00")
    applied_coupon = None
    coupon_message = ""

    code = (coupon_code or "").strip().upper()
    if code:
        coupon = Coupon.objects.filter(code=code).first()
        if not coupon:
            coupon_message = "Coupon code not found."
        else:
            ok, msg = coupon.validate_for_user(user, subtotal)
            coupon_message = msg
            if ok:
                discount_amount = coupon.calculate_discount(subtotal)
                applied_coupon = coupon

    taxable_ratio = (
        (subtotal - discount_amount) / subtotal if subtotal > Decimal("0.00") else Decimal("1.00")
    )
    tax_amount = money(raw_tax_total * taxable_ratio)
    cgst_amount = money(tax_amount / Decimal("2"))
    sgst_amount = money(tax_amount - cgst_amount)

    discounted_subtotal = max(Decimal("0.00"), subtotal - discount_amount)
    if shipping_method == Order.ShippingMethod.EXPRESS:
        shipping_fee = money(store.express_shipping_fee)
    elif discounted_subtotal >= store.free_shipping_threshold or discounted_subtotal == Decimal("0.00"):
        shipping_fee = Decimal("0.00")
    else:
        shipping_fee = money(store.standard_shipping_fee)

    cod_fee = Decimal("0.00")
    if payment_method == Order.PaymentMethod.COD and discounted_subtotal > Decimal("0.00"):
        cod_fee = money(store.cod_fee)

    total_amount = money(discounted_subtotal + tax_amount + shipping_fee + cod_fee)
    free_shipping_remaining = max(Decimal("0.00"), money(store.free_shipping_threshold - discounted_subtotal))

    return {
        "subtotal": money(subtotal),
        "discount_amount": money(discount_amount),
        "coupon": applied_coupon,
        "coupon_code": applied_coupon.code if applied_coupon else "",
        "coupon_message": coupon_message,
        "tax_amount": tax_amount,
        "cgst_amount": cgst_amount,
        "sgst_amount": sgst_amount,
        "shipping_fee": shipping_fee,
        "free_shipping_threshold": money(store.free_shipping_threshold),
        "free_shipping_remaining": free_shipping_remaining,
        "cod_fee": cod_fee,
        "total_amount": total_amount,
        "line_details": line_details,
    }


@transaction.atomic
def create_order_from_cart(
    *,
    user,
    cart,
    shipping_address: dict,
    billing_address: dict,
    shipping_method: str,
    payment_method: str,
    coupon_code: str = "",
    customer_note: str = "",
    request=None,
) -> Order:
    active_items = list(
        cart.items.filter(saved_for_later=False).select_related(
            "product", "variant", "variant__inventory"
        )
    )
    if not active_items:
        raise ValueError("Your cart is empty.")

    for item in active_items:
        if not item.product.is_active or not item.variant.is_active:
            raise ValueError(f"{item.product.name} is currently unavailable.")

    pricing = calculate_cart_pricing(
        items=active_items,
        shipping_method=shipping_method,
        payment_method=payment_method,
        coupon_code=coupon_code or cart.coupon_code,
        user=user,
    )

    store = StoreConfig.get_solo()
    if payment_method == Order.PaymentMethod.COD:
        if not store.cod_enabled:
            raise ValueError("Cash on Delivery is currently disabled.")
        if pricing["total_amount"] > store.cod_max_amount:
            raise ValueError(
                f"Cash on Delivery is only available for orders up to ₹{store.cod_max_amount:,.0f}."
            )

    order_status = (
        Order.Status.CONFIRMED
        if payment_method == Order.PaymentMethod.COD
        else Order.Status.PENDING_PAYMENT
    )

    order = Order.objects.create(
        user=user,
        status=order_status,
        payment_method=payment_method,
        payment_status=Order.PaymentStatus.PENDING,
        shipping_method=shipping_method,
        shipping_address=shipping_address,
        billing_address=billing_address,
        subtotal=pricing["subtotal"],
        discount_amount=pricing["discount_amount"],
        coupon_code=pricing["coupon_code"],
        tax_amount=pricing["tax_amount"],
        cgst_amount=pricing["cgst_amount"],
        sgst_amount=pricing["sgst_amount"],
        shipping_fee=pricing["shipping_fee"],
        cod_fee=pricing["cod_fee"],
        total_amount=pricing["total_amount"],
        customer_note=customer_note[:500],
        confirmed_at=timezone.now() if order_status == Order.Status.CONFIRMED else None,
    )
    order.assign_invoice_number()
    order.save(update_fields=["invoice_number"])

    # Reserve inventory atomically with row locks
    try:
        reserve_stock_for_order(
            order.order_number,
            [(d["variant"], d["quantity"]) for d in pricing["line_details"]],
        )
    except InsufficientStockError as exc:
        raise ValueError(str(exc)) from exc

    # Create immutable order line snapshots
    for detail in pricing["line_details"]:
        product = detail["product"]
        variant = detail["variant"]
        primary_img = variant.image_url or (
            product.images.first().url if product.images.exists() else ""
        )
        OrderItem.objects.create(
            order=order,
            product=product,
            variant=variant,
            product_name=product.name,
            product_slug=product.slug,
            variant_name=variant.name,
            sku=variant.sku,
            hsn_code=product.hsn_code,
            image_url=primary_img,
            unit_price=detail["unit_price"],
            quantity=detail["quantity"],
            tax_rate=detail["tax_rate"],
            tax_amount=detail["line_tax"],
            line_total=money(detail["line_subtotal"] + detail["line_tax"]),
        )

    # Record coupon usage safely
    if pricing["coupon"]:
        coupon = Coupon.objects.select_for_update().get(pk=pricing["coupon"].pk)
        ok, msg = coupon.validate_for_user(user, pricing["subtotal"])
        if not ok:
            raise ValueError(msg)
        coupon.used_count += 1
        coupon.save(update_fields=["used_count", "updated_at"])
        CouponUsage.objects.create(
            coupon=coupon,
            user=user,
            order_number=order.order_number,
            discount_amount=pricing["discount_amount"],
        )

    Shipment.objects.create(order=order)
    OrderStatusHistory.objects.create(
        order=order,
        from_status="",
        to_status=order.status,
        note="Order placed" + (" (Cash on Delivery)" if payment_method == Order.PaymentMethod.COD else " — awaiting payment"),
        actor=user,
    )

    if payment_method == Order.PaymentMethod.COD:
        commit_order_stock(order, actor=user)
        notify_user(
            user=user,
            title=f"Order {order.order_number} confirmed (COD)",
            message=f"Your Cash on Delivery order of ₹{order.total_amount:,.2f} has been confirmed.",
            category=Notification.Category.ORDER,
            link=f"/account/orders/{order.order_number}",
            send_email=True,
        )

    # Clear active cart items
    cart.items.filter(saved_for_later=False).delete()
    cart.coupon_code = ""
    cart.save(update_fields=["coupon_code", "updated_at"])

    log_audit_event(
        action="order.created",
        resource_type="order",
        resource_id=str(order.id),
        description=f"Order {order.order_number} placed for ₹{order.total_amount:,.2f}",
        changes={"payment_method": payment_method, "total": str(order.total_amount)},
        actor=user,
        request=request,
    )
    return order


@transaction.atomic
def transition_order_status(order: Order, new_status: str, note: str = "", actor=None, request=None) -> Order:
    valid_statuses = {choice[0] for choice in Order.Status.choices}
    if new_status not in valid_statuses:
        raise ValueError("Invalid order status.")
    old_status = order.status
    if old_status == new_status:
        return order

    order.status = new_status
    if new_status == Order.Status.CONFIRMED and not order.confirmed_at:
        order.confirmed_at = timezone.now()
        commit_order_stock(order, actor=actor)
    elif new_status == Order.Status.DELIVERED:
        order.delivered_at = timezone.now()
        if order.payment_method == Order.PaymentMethod.COD and order.payment_status == Order.PaymentStatus.PENDING:
            order.payment_status = Order.PaymentStatus.PAID
        if hasattr(order, "shipment"):
            order.shipment.status = Shipment.Status.DELIVERED
            order.shipment.delivered_at = timezone.now()
            order.shipment.save(update_fields=["status", "delivered_at", "updated_at"])
    elif new_status == Order.Status.CANCELLED:
        order.cancelled_at = timezone.now()
        release_or_restock_order(order, actor=actor)
        # Restore coupon usage if order had applied a coupon
        usages = list(
            CouponUsage.objects.select_for_update()
            .select_related("coupon")
            .filter(order_number=order.order_number)
        )
        for usage in usages:
            coupon = Coupon.objects.select_for_update().get(pk=usage.coupon_id)
            coupon.used_count = max(0, coupon.used_count - 1)
            coupon.save(update_fields=["used_count", "updated_at"])
            usage.delete()
        # Automatically refund captured Razorpay payment when order is cancelled
        if (
            order.payment_method == Order.PaymentMethod.RAZORPAY
            and order.payment_status == Order.PaymentStatus.PAID
        ):
            from apps.payments.models import Payment, Refund
            from apps.payments.services import initiate_refund

            captured = Payment.objects.filter(
                order=order,
                status__in=[Payment.Status.CAPTURED, Payment.Status.PARTIALLY_REFUNDED],
            ).first()
            if captured:
                order.save()
                OrderStatusHistory.objects.create(
                    order=order,
                    from_status=old_status,
                    to_status=new_status,
                    note=note[:255],
                    actor=actor,
                )
                already_refunded = sum(
                    r.amount
                    for r in captured.refunds.filter(
                        status__in=[Refund.Status.PENDING, Refund.Status.PROCESSED]
                    )
                )
                refundable = captured.amount - already_refunded
                if refundable > Decimal("0.00"):
                    try:
                        initiate_refund(
                            order=order,
                            amount=refundable,
                            reason=note or f"Automatic refund on cancellation of {order.order_number}",
                            actor=actor,
                            request=request,
                        )
                        order.refresh_from_db()
                        return order
                    except Exception as exc:
                        log_audit_event(
                            action="order.cancel_refund_failed",
                            resource_type="order",
                            resource_id=str(order.id),
                            description=f"Auto-refund failed for {order.order_number}: {exc}",
                            actor=actor,
                            request=request,
                        )

    order.save()
    OrderStatusHistory.objects.create(
        order=order,
        from_status=old_status,
        to_status=new_status,
        note=note[:255],
        actor=actor,
    )
    notify_user(
        user=order.user,
        title=f"Order {order.order_number} is now {order.get_status_display()}",
        message=note or f"Your order {order.order_number} status was updated to {order.get_status_display()}.",
        category=Notification.Category.ORDER,
        link=f"/account/orders/{order.order_number}",
    )
    log_audit_event(
        action="order.status_changed",
        resource_type="order",
        resource_id=str(order.id),
        description=f"{order.order_number}: {old_status} -> {new_status}",
        changes={"from": old_status, "to": new_status, "note": note},
        actor=actor,
        request=request,
    )
    return order

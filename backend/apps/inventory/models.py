import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone
from apps.catalog.models import ProductVariant


class Inventory(models.Model):
    variant = models.OneToOneField(
        ProductVariant, on_delete=models.CASCADE, related_name="inventory"
    )
    quantity_on_hand = models.PositiveIntegerField(default=0)
    quantity_reserved = models.PositiveIntegerField(default=0)
    low_stock_threshold = models.PositiveIntegerField(default=5)
    allow_backorder = models.BooleanField(default=False)
    warehouse_location = models.CharField(max_length=80, default="BLR-MAIN-01")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "inventory"
        verbose_name_plural = "inventory"
        constraints = [
            models.CheckConstraint(
                condition=models.Q(quantity_on_hand__gte=0),
                name="inventory_on_hand_non_negative",
            ),
            models.CheckConstraint(
                condition=models.Q(quantity_reserved__gte=0),
                name="inventory_reserved_non_negative",
            ),
        ]

    @property
    def quantity_available(self) -> int:
        return max(0, self.quantity_on_hand - self.quantity_reserved)

    @property
    def is_low_stock(self) -> bool:
        return 0 < self.quantity_available <= self.low_stock_threshold

    @property
    def is_in_stock(self) -> bool:
        return self.quantity_available > 0 or self.allow_backorder

    def __str__(self) -> str:
        return f"Stock<{self.variant.sku}: {self.quantity_available}/{self.quantity_on_hand}>"


class StockReservation(models.Model):
    class Status(models.TextChoices):
        ACTIVE = "active", "Active"
        COMMITTED = "committed", "Committed"
        RELEASED = "released", "Released"
        EXPIRED = "expired", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    inventory = models.ForeignKey(
        Inventory, on_delete=models.CASCADE, related_name="reservations"
    )
    order_number = models.CharField(max_length=40, db_index=True)
    quantity = models.PositiveIntegerField()
    status = models.CharField(
        max_length=15, choices=Status.choices, default=Status.ACTIVE, db_index=True
    )
    expires_at = models.DateTimeField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "stock_reservations"
        indexes = [
            models.Index(fields=["status", "expires_at"]),
        ]

    @property
    def is_expired(self) -> bool:
        return self.status == self.Status.ACTIVE and self.expires_at < timezone.now()


class InventoryTransaction(models.Model):
    class Reason(models.TextChoices):
        INITIAL = "initial", "Initial Stock"
        RESTOCK = "restock", "Restock"
        ORDER_RESERVE = "order_reserve", "Order Reservation"
        ORDER_COMMIT = "order_commit", "Order Deduction"
        ORDER_RELEASE = "order_release", "Reservation Released"
        ORDER_CANCEL = "order_cancel", "Order Cancellation Restock"
        RETURN = "return", "Customer Return Restock"
        ADJUSTMENT = "adjustment", "Manual Adjustment"
        DAMAGED = "damaged", "Damaged / Write-off"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    inventory = models.ForeignKey(
        Inventory, on_delete=models.CASCADE, related_name="transactions"
    )
    quantity_delta = models.IntegerField()
    balance_after = models.IntegerField()
    reason = models.CharField(max_length=25, choices=Reason.choices)
    reference = models.CharField(max_length=80, blank=True)
    note = models.CharField(max_length=255, blank=True)
    actor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name="inventory_actions",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "inventory_transactions"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["inventory", "-created_at"]),
        ]

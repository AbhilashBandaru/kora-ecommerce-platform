import uuid
from decimal import Decimal
from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Coupon(models.Model):
    class DiscountType(models.TextChoices):
        PERCENTAGE = "percentage", "Percentage"
        FIXED = "fixed", "Fixed Amount"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=40, unique=True, db_index=True)
    title = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    discount_type = models.CharField(
        max_length=15, choices=DiscountType.choices, default=DiscountType.PERCENTAGE
    )
    discount_value = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(Decimal("0.01"))],
    )
    min_order_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("0.00")
    )
    max_discount_amount = models.DecimalField(
        max_digits=12, decimal_places=2, null=True, blank=True
    )
    usage_limit = models.PositiveIntegerField(
        null=True, blank=True, help_text="Total global uses allowed"
    )
    per_user_limit = models.PositiveIntegerField(default=1)
    used_count = models.PositiveIntegerField(default=0)
    starts_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "coupons"
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        self.code = self.code.strip().upper()
        super().save(*args, **kwargs)

    def calculate_discount(self, subtotal: Decimal) -> Decimal:
        if subtotal < self.min_order_amount:
            return Decimal("0.00")
        if self.discount_type == self.DiscountType.PERCENTAGE:
            discount = (subtotal * self.discount_value) / Decimal("100")
            if self.max_discount_amount is not None:
                discount = min(discount, self.max_discount_amount)
        else:
            discount = self.discount_value
        return min(discount, subtotal).quantize(Decimal("0.01"))

    def validate_for_user(self, user, subtotal: Decimal) -> tuple[bool, str]:
        now = timezone.now()
        if not self.is_active:
            return False, "This coupon is no longer active."
        if self.starts_at and self.starts_at > now:
            return False, "This coupon is not active yet."
        if self.expires_at and self.expires_at < now:
            return False, "This coupon has expired."
        if self.usage_limit is not None and self.used_count >= self.usage_limit:
            return False, "This coupon has reached its usage limit."
        if subtotal < self.min_order_amount:
            return (
                False,
                f"Minimum order amount of ₹{self.min_order_amount:,.0f} required.",
            )
        if user and user.is_authenticated:
            user_uses = self.usages.filter(user=user).count()
            if user_uses >= self.per_user_limit:
                return False, "You have already used this coupon the maximum number of times."
        return True, "Coupon applied."

    def __str__(self) -> str:
        return self.code


class CouponUsage(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    coupon = models.ForeignKey(Coupon, on_delete=models.CASCADE, related_name="usages")
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="coupon_usages"
    )
    order_number = models.CharField(max_length=40)
    discount_amount = models.DecimalField(max_digits=12, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "coupon_usages"
        indexes = [
            models.Index(fields=["coupon", "user"]),
        ]


class StoreConfig(models.Model):
    singleton_key = models.CharField(max_length=20, unique=True, default="default")
    store_name = models.CharField(max_length=120, default="KORA")
    gst_number = models.CharField(max_length=20, default="29AABCK1234M1Z5")
    default_gst_rate = models.DecimalField(
        max_digits=5, decimal_places=2, default=Decimal("18.00")
    )
    free_shipping_threshold = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("2999.00")
    )
    standard_shipping_fee = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("149.00")
    )
    express_shipping_fee = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("299.00")
    )
    cod_enabled = models.BooleanField(default=True)
    cod_fee = models.DecimalField(
        max_digits=10, decimal_places=2, default=Decimal("49.00")
    )
    cod_max_amount = models.DecimalField(
        max_digits=12, decimal_places=2, default=Decimal("25000.00")
    )
    support_email = models.EmailField(default="support@kora.example.com")
    support_phone = models.CharField(max_length=25, default="+91 80 4000 1234")
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "store_config"

    @classmethod
    def get_solo(cls) -> "StoreConfig":
        obj, _ = cls.objects.get_or_create(singleton_key="default")
        return obj

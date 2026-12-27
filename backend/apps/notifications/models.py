import uuid
from django.conf import settings
from django.db import models


class Notification(models.Model):
    class Channel(models.TextChoices):
        EMAIL = "email", "Email"
        IN_APP = "in_app", "In-App"

    class Category(models.TextChoices):
        ORDER = "order", "Order Update"
        PAYMENT = "payment", "Payment"
        SHIPPING = "shipping", "Shipping"
        ACCOUNT = "account", "Account"
        RETURN = "return", "Return & Refund"
        PROMO = "promo", "Promotion"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications"
    )
    channel = models.CharField(
        max_length=15, choices=Channel.choices, default=Channel.IN_APP
    )
    category = models.CharField(
        max_length=20, choices=Category.choices, default=Category.ORDER
    )
    title = models.CharField(max_length=180)
    message = models.TextField()
    link = models.CharField(max_length=255, blank=True)
    is_read = models.BooleanField(default=False, db_index=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = "notifications"
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["user", "is_read"]),
        ]

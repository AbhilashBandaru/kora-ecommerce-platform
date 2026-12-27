from django.contrib import admin
from .models import Payment, PaymentEvent, Refund


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("order", "provider", "provider_order_id", "amount", "status", "is_simulated", "created_at")
    list_filter = ("status", "provider", "is_simulated")


@admin.register(PaymentEvent)
class PaymentEventAdmin(admin.ModelAdmin):
    list_display = ("event_id", "event_type", "source", "signature_valid", "processed", "created_at")


@admin.register(Refund)
class RefundAdmin(admin.ModelAdmin):
    list_display = ("order", "amount", "status", "provider_refund_id", "created_at")

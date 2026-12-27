from django.contrib import admin
from .models import Order, OrderItem, OrderStatusHistory, ReturnRequest, Shipment


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    readonly_fields = ("product_name", "variant_name", "sku", "unit_price", "quantity", "tax_amount", "line_total")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = ("order_number", "user", "status", "payment_method", "payment_status", "total_amount", "placed_at")
    list_filter = ("status", "payment_status", "payment_method")
    search_fields = ("order_number", "user__email")
    inlines = [OrderItemInline]


admin.site.register(OrderStatusHistory)
admin.site.register(Shipment)
admin.site.register(ReturnRequest)

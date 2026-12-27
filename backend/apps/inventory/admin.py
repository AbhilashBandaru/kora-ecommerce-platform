from django.contrib import admin
from .models import Inventory, InventoryTransaction, StockReservation


@admin.register(Inventory)
class InventoryAdmin(admin.ModelAdmin):
    list_display = ("variant", "quantity_on_hand", "quantity_reserved", "low_stock_threshold", "warehouse_location")


@admin.register(StockReservation)
class StockReservationAdmin(admin.ModelAdmin):
    list_display = ("order_number", "inventory", "quantity", "status", "expires_at")


@admin.register(InventoryTransaction)
class InventoryTransactionAdmin(admin.ModelAdmin):
    list_display = ("inventory", "quantity_delta", "balance_after", "reason", "reference", "created_at")

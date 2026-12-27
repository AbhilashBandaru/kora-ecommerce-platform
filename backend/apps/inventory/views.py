from django.db.models import F
from rest_framework import serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.accounts.permissions import IsAdminRole
from apps.audit.services import log_audit_event
from .models import Inventory, InventoryTransaction
from .services import adjust_inventory


class InventorySerializer(serializers.ModelSerializer):
    sku = serializers.CharField(source="variant.sku", read_only=True)
    variant_name = serializers.CharField(source="variant.name", read_only=True)
    product_name = serializers.CharField(source="variant.product.name", read_only=True)
    product_slug = serializers.CharField(source="variant.product.slug", read_only=True)
    quantity_available = serializers.ReadOnlyField()
    is_low_stock = serializers.ReadOnlyField()
    is_in_stock = serializers.ReadOnlyField()

    class Meta:
        model = Inventory
        fields = [
            "id",
            "sku",
            "variant_name",
            "product_name",
            "product_slug",
            "quantity_on_hand",
            "quantity_reserved",
            "quantity_available",
            "low_stock_threshold",
            "allow_backorder",
            "warehouse_location",
            "is_low_stock",
            "is_in_stock",
            "updated_at",
        ]


class InventoryTransactionSerializer(serializers.ModelSerializer):
    sku = serializers.CharField(source="inventory.variant.sku", read_only=True)
    actor_email = serializers.CharField(source="actor.email", read_only=True, default="system")

    class Meta:
        model = InventoryTransaction
        fields = [
            "id",
            "sku",
            "quantity_delta",
            "balance_after",
            "reason",
            "reference",
            "note",
            "actor_email",
            "created_at",
        ]


class AdminInventoryViewSet(viewsets.ModelViewSet):
    serializer_class = InventorySerializer
    permission_classes = [IsAdminRole]
    http_method_names = ["get", "patch", "post", "head", "options"]
    search_fields = ["variant__sku", "variant__product__name", "warehouse_location"]
    queryset = Inventory.objects.select_related("variant", "variant__product").order_by(
        "quantity_on_hand"
    )

    def get_queryset(self):
        qs = super().get_queryset()
        if self.request.query_params.get("low_stock") == "true":
            qs = qs.filter(
                quantity_on_hand__lte=F("quantity_reserved") + F("low_stock_threshold")
            )
        return qs

    @action(detail=True, methods=["post"])
    def adjust(self, request, pk=None):
        inventory = self.get_object()
        try:
            new_qty = int(request.data.get("quantity_on_hand"))
        except (TypeError, ValueError):
            return Response(
                {"detail": "quantity_on_hand must be a valid integer."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        reason = request.data.get("reason", InventoryTransaction.Reason.ADJUSTMENT)
        note = request.data.get("note", "")
        try:
            updated = adjust_inventory(
                inventory=inventory,
                new_quantity=new_qty,
                reason=reason,
                note=note,
                actor=request.user,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        log_audit_event(
            action="admin.inventory_adjusted",
            resource_type="inventory",
            resource_id=str(inventory.id),
            description=f"SKU {inventory.variant.sku} adjusted to {new_qty}",
            actor=request.user,
            request=request,
        )
        return Response(InventorySerializer(updated).data)

    @action(detail=True, methods=["get"])
    def transactions(self, request, pk=None):
        inventory = self.get_object()
        qs = inventory.transactions.select_related("actor", "inventory__variant")[:50]
        return Response(InventoryTransactionSerializer(qs, many=True).data)

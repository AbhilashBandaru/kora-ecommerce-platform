from django.http import HttpResponse
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from apps.accounts.models import Address
from apps.accounts.permissions import IsAdminRole
from apps.audit.services import log_audit_event
from apps.cart.views import get_or_create_cart
from apps.inventory.models import InventoryTransaction
from apps.inventory.services import release_or_restock_order
from apps.notifications.models import Notification
from apps.notifications.services import notify_user
from .invoices import generate_invoice_pdf
from .models import Order, OrderItem, OrderStatusHistory, ReturnRequest, Shipment
from .services import create_order_from_cart, transition_order_status


class OrderItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = OrderItem
        fields = [
            "id",
            "product",
            "variant",
            "product_name",
            "product_slug",
            "variant_name",
            "sku",
            "hsn_code",
            "image_url",
            "unit_price",
            "quantity",
            "tax_rate",
            "tax_amount",
            "line_total",
        ]


class OrderStatusHistorySerializer(serializers.ModelSerializer):
    actor_email = serializers.CharField(source="actor.email", read_only=True, default="system")

    class Meta:
        model = OrderStatusHistory
        fields = ["id", "from_status", "to_status", "note", "actor_email", "created_at"]


class ShipmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Shipment
        fields = [
            "id",
            "carrier",
            "tracking_number",
            "tracking_url",
            "status",
            "estimated_delivery",
            "shipped_at",
            "delivered_at",
            "notes",
            "updated_at",
        ]


class ReturnRequestSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    customer_email = serializers.CharField(source="user.email", read_only=True)

    class Meta:
        model = ReturnRequest
        fields = [
            "id",
            "order",
            "order_number",
            "customer_email",
            "reason",
            "description",
            "status",
            "refund_amount",
            "admin_note",
            "restock_items",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ["id", "order", "status", "refund_amount", "admin_note", "created_at", "updated_at"]


class OrderSerializer(serializers.ModelSerializer):
    items = OrderItemSerializer(many=True, read_only=True)
    status_history = OrderStatusHistorySerializer(many=True, read_only=True)
    shipment = ShipmentSerializer(read_only=True)
    return_requests = ReturnRequestSerializer(many=True, read_only=True)
    can_cancel = serializers.SerializerMethodField()
    can_return = serializers.SerializerMethodField()
    customer_email = serializers.CharField(source="user.email", read_only=True)
    customer_name = serializers.CharField(source="user.full_name", read_only=True)
    status_display = serializers.CharField(source="get_status_display", read_only=True)
    payment_status_display = serializers.CharField(source="get_payment_status_display", read_only=True)
    payment_method_display = serializers.CharField(source="get_payment_method_display", read_only=True)

    class Meta:
        model = Order
        fields = [
            "id",
            "order_number",
            "invoice_number",
            "customer_email",
            "customer_name",
            "status",
            "status_display",
            "payment_method",
            "payment_method_display",
            "payment_status",
            "payment_status_display",
            "shipping_method",
            "shipping_address",
            "billing_address",
            "subtotal",
            "discount_amount",
            "coupon_code",
            "tax_amount",
            "cgst_amount",
            "sgst_amount",
            "shipping_fee",
            "cod_fee",
            "total_amount",
            "currency",
            "customer_note",
            "internal_note",
            "can_cancel",
            "can_return",
            "items",
            "status_history",
            "shipment",
            "return_requests",
            "placed_at",
            "confirmed_at",
            "delivered_at",
            "cancelled_at",
            "updated_at",
        ]

    def get_can_cancel(self, obj):
        return obj.can_cancel()

    def get_can_return(self, obj):
        return obj.can_return()


class CheckoutSerializer(serializers.Serializer):
    shipping_address_id = serializers.UUIDField(required=False)
    shipping_address = serializers.DictField(required=False)
    billing_address_id = serializers.UUIDField(required=False)
    billing_same_as_shipping = serializers.BooleanField(default=True)
    shipping_method = serializers.ChoiceField(
        choices=Order.ShippingMethod.choices, default=Order.ShippingMethod.STANDARD
    )
    payment_method = serializers.ChoiceField(
        choices=Order.PaymentMethod.choices, default=Order.PaymentMethod.RAZORPAY
    )
    coupon_code = serializers.CharField(required=False, allow_blank=True, default="")
    customer_note = serializers.CharField(required=False, allow_blank=True, default="")

    def validate(self, attrs):
        if not attrs.get("shipping_address_id") and not attrs.get("shipping_address"):
            raise serializers.ValidationError("Please select or provide a shipping address.")
        return attrs


def _validate_address_dict(data: dict) -> dict:
    required = ["recipient_name", "phone", "line1", "city", "state", "postal_code"]
    for field in required:
        if not str(data.get(field, "")).strip():
            raise serializers.ValidationError(f"Address field '{field}' is required.")
    return {
        "recipient_name": str(data["recipient_name"]).strip()[:120],
        "phone": str(data["phone"]).strip()[:20],
        "line1": str(data["line1"]).strip()[:255],
        "line2": str(data.get("line2", "")).strip()[:255],
        "landmark": str(data.get("landmark", "")).strip()[:120],
        "city": str(data["city"]).strip()[:100],
        "state": str(data["state"]).strip()[:100],
        "postal_code": str(data["postal_code"]).strip()[:20],
        "country": str(data.get("country", "India")).strip()[:80],
    }


class OrderViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [permissions.IsAuthenticated]
    lookup_field = "order_number"

    def get_queryset(self):
        return (
            Order.objects.filter(user=self.request.user)
            .select_related("user", "shipment")
            .prefetch_related("items", "status_history__actor", "return_requests")
            .order_by("-placed_at")
        )

    @action(detail=False, methods=["post"])
    def checkout(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data

        if data.get("shipping_address_id"):
            addr = Address.objects.filter(
                id=data["shipping_address_id"], user=request.user
            ).first()
            if not addr:
                return Response(
                    {"detail": "Selected shipping address was not found."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            shipping_snapshot = addr.to_snapshot()
        else:
            shipping_snapshot = _validate_address_dict(data["shipping_address"])

        if data.get("billing_same_as_shipping", True):
            billing_snapshot = shipping_snapshot
        elif data.get("billing_address_id"):
            baddr = Address.objects.filter(
                id=data["billing_address_id"], user=request.user
            ).first()
            billing_snapshot = baddr.to_snapshot() if baddr else shipping_snapshot
        else:
            billing_snapshot = shipping_snapshot

        cart = get_or_create_cart(request)
        try:
            order = create_order_from_cart(
                user=request.user,
                cart=cart,
                shipping_address=shipping_snapshot,
                billing_address=billing_snapshot,
                shipping_method=data["shipping_method"],
                payment_method=data["payment_method"],
                coupon_code=data.get("coupon_code", ""),
                customer_note=data.get("customer_note", ""),
                request=request,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        response_data = {"order": OrderSerializer(order).data}
        if order.payment_method == Order.PaymentMethod.RAZORPAY:
            from apps.payments.services import create_razorpay_order_for_order

            try:
                _, rzp_payload = create_razorpay_order_for_order(order, request=request)
                response_data["razorpay"] = rzp_payload
            except ValueError as exc:
                return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        return Response(response_data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def cancel(self, request, order_number=None):
        order = self.get_object()
        if not order.can_cancel():
            return Response(
                {"detail": "This order can no longer be cancelled."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        reason = str(request.data.get("reason", "Cancelled by customer")).strip()[:250]
        transition_order_status(
            order, Order.Status.CANCELLED, note=reason, actor=request.user, request=request
        )
        return Response(OrderSerializer(order).data)

    @action(detail=True, methods=["post"], url_path="return")
    def request_return(self, request, order_number=None):
        order = self.get_object()
        if not order.can_return():
            return Response(
                {"detail": "This order is not eligible for return (must be delivered within 14 days)."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if order.return_requests.filter(
            status__in=[ReturnRequest.Status.REQUESTED, ReturnRequest.Status.APPROVED]
        ).exists():
            return Response(
                {"detail": "A return request is already active for this order."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = ReturnRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        ret = serializer.save(
            order=order,
            user=request.user,
            refund_amount=order.total_amount,
        )
        transition_order_status(
            order,
            Order.Status.RETURN_REQUESTED,
            note=f"Return requested: {ret.get_reason_display()}",
            actor=request.user,
            request=request,
        )
        return Response(ReturnRequestSerializer(ret).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"])
    def invoice(self, request, order_number=None):
        order = self.get_object()
        pdf_bytes = generate_invoice_pdf(order)
        response = HttpResponse(pdf_bytes, content_type="application/pdf")
        response["Content-Disposition"] = f'attachment; filename="{order.invoice_number or order.order_number}.pdf"'
        return response


class AdminOrderViewSet(viewsets.ModelViewSet):
    serializer_class = OrderSerializer
    permission_classes = [IsAdminRole]
    http_method_names = ["get", "patch", "post", "head", "options"]
    filterset_fields = ["status", "payment_status", "payment_method"]
    search_fields = ["order_number", "user__email", "user__first_name", "invoice_number"]
    ordering_fields = ["placed_at", "total_amount", "status"]

    def get_queryset(self):
        return (
            Order.objects.all()
            .select_related("user", "shipment")
            .prefetch_related("items", "status_history__actor", "return_requests")
            .order_by("-placed_at")
        )

    @action(detail=True, methods=["post"])
    def update_status(self, request, pk=None):
        order = self.get_object()
        new_status = request.data.get("status")
        note = str(request.data.get("note", "")).strip()
        try:
            updated = transition_order_status(
                order, new_status, note=note, actor=request.user, request=request
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(OrderSerializer(updated).data)

    @action(detail=True, methods=["patch"])
    def shipment(self, request, pk=None):
        order = self.get_object()
        shipment, _ = Shipment.objects.get_or_create(order=order)
        serializer = ShipmentSerializer(shipment, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        if serializer.validated_data.get("tracking_number") and order.status in {
            Order.Status.CONFIRMED,
            Order.Status.PROCESSING,
            Order.Status.PACKED,
        }:
            transition_order_status(
                order,
                Order.Status.SHIPPED,
                note=f"Shipped via {shipment.carrier} ({shipment.tracking_number})",
                actor=request.user,
                request=request,
            )
        return Response(OrderSerializer(order).data)


class AdminReturnRequestViewSet(viewsets.ModelViewSet):
    serializer_class = ReturnRequestSerializer
    permission_classes = [IsAdminRole]
    http_method_names = ["get", "patch", "head", "options"]
    filterset_fields = ["status", "reason"]
    queryset = ReturnRequest.objects.select_related("order", "user").order_by("-created_at")

    def partial_update(self, request, *args, **kwargs):
        ret = self.get_object()
        new_status = request.data.get("status", ret.status)
        admin_note = request.data.get("admin_note", ret.admin_note)
        restock = request.data.get("restock_items", ret.restock_items)

        ret.status = new_status
        ret.admin_note = admin_note
        ret.restock_items = bool(restock)
        ret.save()

        if new_status == ReturnRequest.Status.RECEIVED and ret.restock_items:
            release_or_restock_order(
                ret.order, reason=InventoryTransaction.Reason.RETURN, actor=request.user
            )
            transition_order_status(
                ret.order,
                Order.Status.RETURNED,
                note="Returned items received and restocked.",
                actor=request.user,
                request=request,
            )
        elif new_status == ReturnRequest.Status.APPROVED:
            notify_user(
                user=ret.user,
                title=f"Return approved for {ret.order.order_number}",
                message=admin_note or "Your return request has been approved. Our courier will contact you shortly.",
                category=Notification.Category.RETURN,
                link=f"/account/orders/{ret.order.order_number}",
            )
        log_audit_event(
            action="admin.return_updated",
            resource_type="return_request",
            resource_id=str(ret.id),
            description=f"Return for {ret.order.order_number} marked {new_status}",
            actor=request.user,
            request=request,
        )
        return Response(ReturnRequestSerializer(ret).data)

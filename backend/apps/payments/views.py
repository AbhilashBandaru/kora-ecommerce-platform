import json
import secrets
from decimal import Decimal
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_exempt
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from apps.accounts.permissions import IsAdminRole, IsStrictAdmin
from apps.orders.models import Order
from .models import Payment, PaymentEvent, Refund
from .services import (
    create_razorpay_order_for_order,
    initiate_refund,
    mark_payment_captured,
    mark_payment_failed,
    verify_razorpay_signature,
    verify_webhook_signature,
)


class RefundSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    initiated_by_email = serializers.CharField(source="initiated_by.email", read_only=True, default="system")

    class Meta:
        model = Refund
        fields = [
            "id",
            "order",
            "order_number",
            "payment",
            "provider_refund_id",
            "amount",
            "reason",
            "status",
            "initiated_by_email",
            "created_at",
        ]


class PaymentSerializer(serializers.ModelSerializer):
    order_number = serializers.CharField(source="order.order_number", read_only=True)
    customer_email = serializers.CharField(source="order.user.email", read_only=True)
    refunds = RefundSerializer(many=True, read_only=True)

    class Meta:
        model = Payment
        fields = [
            "id",
            "order",
            "order_number",
            "customer_email",
            "provider",
            "provider_order_id",
            "provider_payment_id",
            "amount",
            "currency",
            "status",
            "method",
            "failure_code",
            "failure_reason",
            "is_simulated",
            "refunds",
            "created_at",
            "updated_at",
        ]


class CreateRazorpayOrderView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment"

    def post(self, request):
        order_number = request.data.get("order_number")
        order = Order.objects.filter(order_number=order_number, user=request.user).first()
        if not order:
            return Response({"detail": "Order not found."}, status=status.HTTP_404_NOT_FOUND)
        if order.payment_status == Order.PaymentStatus.PAID:
            return Response({"detail": "Order is already paid."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            payment, payload = create_razorpay_order_for_order(order, request=request)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response({"payment_id": str(payment.id), "razorpay": payload})


class VerifyRazorpayPaymentView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment"

    def post(self, request):
        rzp_order_id = request.data.get("razorpay_order_id", "")
        rzp_payment_id = request.data.get("razorpay_payment_id", "")
        rzp_signature = request.data.get("razorpay_signature", "")
        method = str(request.data.get("method", "upi"))[:40]

        payment = (
            Payment.objects.select_related("order")
            .filter(provider_order_id=rzp_order_id, order__user=request.user)
            .first()
        )
        if not payment:
            return Response({"detail": "Payment record not found."}, status=status.HTTP_404_NOT_FOUND)

        if payment.is_simulated:
            return Response(
                {"detail": "Simulated payment orders cannot be verified through the live Razorpay endpoint."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if payment.status == Payment.Status.CAPTURED:
            return Response(
                {"detail": "Payment already verified.", "payment": PaymentSerializer(payment).data}
            )

        if not verify_razorpay_signature(rzp_order_id, rzp_payment_id, rzp_signature):
            mark_payment_failed(
                payment=payment,
                reason="Invalid payment signature.",
                code="INVALID_SIGNATURE",
            )
            return Response(
                {"detail": "Payment signature verification failed."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        updated = mark_payment_captured(
            payment=payment,
            provider_payment_id=rzp_payment_id,
            signature=rzp_signature,
            method=method,
            source="verify",
            request=request,
        )
        return Response(
            {
                "detail": "Payment verified and order confirmed.",
                "payment": PaymentSerializer(updated).data,
                "order_number": updated.order.order_number,
            }
        )


class SimulateTestPaymentView(APIView):
    """Explicitly gated TEST-MODE-ONLY endpoint when Razorpay keys are placeholders."""

    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment"

    def post(self, request):
        import hashlib
        import hmac
        from django.conf import settings

        if not settings.ENABLE_DEMO_PAYMENT_SIMULATOR or settings.RAZORPAY_MODE != "test":
            return Response(
                {"detail": "Test payment simulator is disabled."},
                status=status.HTTP_403_FORBIDDEN,
            )

        rzp_order_id = request.data.get("razorpay_order_id", "")
        outcome = request.data.get("outcome", "success")
        method = str(request.data.get("method", "upi"))[:40]

        payment = (
            Payment.objects.select_related("order")
            .filter(provider_order_id=rzp_order_id, order__user=request.user, is_simulated=True)
            .first()
        )
        if not payment:
            return Response(
                {"detail": "Simulated test payment order not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if outcome == "fail":
            updated = mark_payment_failed(
                payment=payment,
                reason="Simulated test payment failure.",
                code="TEST_DECLINED",
                event_id=f"sim_fail_{secrets.token_hex(6)}",
                source="simulator",
            )
            return Response(
                {"detail": "Payment declined (test mode).", "payment": PaymentSerializer(updated).data},
                status=status.HTTP_402_PAYMENT_REQUIRED,
            )

        fake_payment_id = f"pay_test_{secrets.token_hex(7)}"
        # Distinct sandbox-only HMAC key; never accepted by VerifyRazorpayPaymentView
        demo_secret = "kora_sandbox_simulator_only_" + settings.SECRET_KEY[:12]
        signature = hmac.new(
            demo_secret.encode("utf-8"),
            f"{rzp_order_id}|{fake_payment_id}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

        updated = mark_payment_captured(
            payment=payment,
            provider_payment_id=fake_payment_id,
            signature=signature,
            method=method,
            source="simulator",
            request=request,
        )
        return Response(
            {
                "detail": "Test payment verified (sandbox simulator) and order confirmed.",
                "payment": PaymentSerializer(updated).data,
                "order_number": updated.order.order_number,
            }
        )


@method_decorator(csrf_exempt, name="dispatch")
class RazorpayWebhookView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "webhook"

    def post(self, request):
        raw_body = request.body
        signature = request.headers.get("X-Razorpay-Signature", "")
        if not verify_webhook_signature(raw_body, signature):
            return Response(
                {"detail": "Invalid webhook signature."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            payload = json.loads(raw_body.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            return Response({"detail": "Invalid JSON payload."}, status=status.HTTP_400_BAD_REQUEST)

        event_type = payload.get("event", "")
        event_id = request.headers.get("X-Razorpay-Event-Id") or payload.get("event_id")
        entity = payload.get("payload", {}).get("payment", {}).get("entity", {})
        rzp_order_id = entity.get("order_id", "")
        rzp_payment_id = entity.get("id", "")
        event_id = event_id or f"{event_type}_{rzp_payment_id}_{rzp_order_id}"

        # Idempotency check
        if PaymentEvent.objects.filter(event_id=event_id, processed=True).exists():
            return Response({"status": "duplicate_ignored"})

        payment = Payment.objects.filter(provider_order_id=rzp_order_id).first()
        if not payment:
            PaymentEvent.objects.get_or_create(
                event_id=event_id,
                defaults={
                    "event_type": event_type,
                    "source": "webhook",
                    "signature_valid": True,
                    "processed": False,
                    "payload": payload,
                    "error_message": f"Order {rzp_order_id} not found",
                },
            )
            return Response({"status": "payment_not_found"})

        if event_type in {"payment.captured", "order.paid"}:
            mark_payment_captured(
                payment=payment,
                provider_payment_id=rzp_payment_id,
                method=entity.get("method", "razorpay"),
                source="webhook",
                event_id=event_id,
            )
        elif event_type == "payment.failed":
            mark_payment_failed(
                payment=payment,
                reason=entity.get("error_description", "Payment failed"),
                code=entity.get("error_code", "PAYMENT_FAILED"),
                event_id=event_id,
                source="webhook",
            )
        else:
            PaymentEvent.objects.get_or_create(
                event_id=event_id,
                defaults={
                    "payment": payment,
                    "event_type": event_type,
                    "source": "webhook",
                    "signature_valid": True,
                    "processed": True,
                    "payload": payload,
                },
            )

        return Response({"status": "ok"})


class AdminPaymentViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = PaymentSerializer
    permission_classes = [IsAdminRole]
    filterset_fields = ["status", "provider", "is_simulated"]
    search_fields = ["order__order_number", "provider_order_id", "provider_payment_id", "order__user__email"]
    queryset = Payment.objects.select_related("order", "order__user").prefetch_related("refunds").order_by("-created_at")

    @action(detail=True, methods=["post"], permission_classes=[IsStrictAdmin])
    def refund(self, request, pk=None):
        payment = self.get_object()
        try:
            amount = Decimal(str(request.data.get("amount", payment.amount)))
        except Exception:
            return Response({"detail": "Invalid refund amount."}, status=status.HTTP_400_BAD_REQUEST)
        reason = str(request.data.get("reason", "Refund issued by admin")).strip()
        try:
            refund = initiate_refund(
                order=payment.order,
                amount=amount,
                reason=reason,
                actor=request.user,
                request=request,
            )
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)
        return Response(RefundSerializer(refund).data, status=status.HTTP_201_CREATED)

import hashlib
import hmac
import logging
import secrets
from decimal import Decimal
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from apps.audit.services import log_audit_event
from apps.inventory.services import commit_order_stock
from apps.notifications.models import Notification
from apps.notifications.services import notify_user
from apps.orders.models import Order, OrderStatusHistory
from .models import Payment, PaymentEvent, Refund

logger = logging.getLogger(__name__)


def _is_placeholder_key(val: str) -> bool:
    lowered = (val or "").lower()
    return not lowered or "placeholder" in lowered or "replace_with" in lowered


def is_razorpay_live_configured() -> bool:
    key_id = settings.RAZORPAY_KEY_ID or ""
    if "unit_test" in key_id.lower():
        return False
    if key_id.startswith("rzp_live_") and not getattr(settings, "ALLOW_LIVE_PAYMENTS", False):
        return False
    return not _is_placeholder_key(key_id) and not _is_placeholder_key(
        settings.RAZORPAY_KEY_SECRET
    )


def compute_payment_signature(order_id: str, payment_id: str, secret: str) -> str:
    if not secret:
        raise ValueError("Razorpay secret key is required to compute payment signature.")
    message = f"{order_id}|{payment_id}".encode("utf-8")
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def verify_razorpay_signature(order_id: str, payment_id: str, signature: str) -> bool:
    """Strictly fail-closed HMAC-SHA256 verification using configured RAZORPAY_KEY_SECRET."""
    if not order_id or not payment_id or not signature:
        return False
    secret = settings.RAZORPAY_KEY_SECRET or ""
    if not secret or _is_placeholder_key(secret):
        logger.warning("Rejected payment signature verification: RAZORPAY_KEY_SECRET is missing or placeholder.")
        return False
    expected = compute_payment_signature(order_id, payment_id, secret)
    return hmac.compare_digest(expected, signature)


def verify_webhook_signature(raw_body: bytes, signature: str) -> bool:
    if not signature:
        return False
    secret = settings.RAZORPAY_WEBHOOK_SECRET or ""
    if not secret or _is_placeholder_key(secret):
        return False
    expected = hmac.new(secret.encode("utf-8"), raw_body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)


@transaction.atomic
def create_razorpay_order_for_order(order: Order, request=None) -> tuple[Payment, dict]:
    """Create a server-side Razorpay order (idempotent per unpaid order)."""
    if settings.RAZORPAY_MODE == "live" and not getattr(settings, "ALLOW_LIVE_PAYMENTS", False):
        raise ValueError("Live Razorpay mode is disabled for safety.")

    existing = (
        Payment.objects.select_for_update()
        .filter(
            order=order,
            provider=Payment.Provider.RAZORPAY,
            status__in=[Payment.Status.CREATED, Payment.Status.AUTHORIZED],
        )
        .first()
    )
    amount_paise = int((order.total_amount * Decimal("100")).quantize(Decimal("1")))
    if existing and existing.amount_paise == amount_paise and existing.provider_order_id:
        return existing, {
            "razorpay_order_id": existing.provider_order_id,
            "amount": existing.amount_paise,
            "currency": existing.currency,
            "key_id": settings.RAZORPAY_KEY_ID,
            "is_simulated": existing.is_simulated,
        }

    idempotency_key = f"rzp_{order.order_number}_{amount_paise}_{secrets.token_hex(4)}"
    is_simulated = False
    provider_order_id = None

    if is_razorpay_live_configured():
        import razorpay

        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        rzp_order = client.order.create(
            {
                "amount": amount_paise,
                "currency": order.currency,
                "receipt": order.order_number,
                "notes": {"order_number": order.order_number, "user_id": str(order.user_id)},
            }
        )
        provider_order_id = rzp_order["id"]
    elif settings.ENABLE_DEMO_PAYMENT_SIMULATOR:
        is_simulated = True
        provider_order_id = f"order_test_{secrets.token_hex(7)}"
    else:
        raise ValueError("Razorpay test credentials are not configured.")

    payment = Payment.objects.create(
        order=order,
        provider=Payment.Provider.RAZORPAY,
        provider_order_id=provider_order_id,
        amount=order.total_amount,
        amount_paise=amount_paise,
        currency=order.currency,
        status=Payment.Status.CREATED,
        is_simulated=is_simulated,
        idempotency_key=idempotency_key,
        metadata={"receipt": order.order_number, "mode": settings.RAZORPAY_MODE},
    )

    log_audit_event(
        action="payment.order_created",
        resource_type="payment",
        resource_id=str(payment.id),
        description=f"Created Razorpay order {provider_order_id} for {order.order_number}",
        changes={"amount": str(order.total_amount), "simulated": is_simulated},
        actor=order.user,
        request=request,
    )

    return payment, {
        "razorpay_order_id": provider_order_id,
        "amount": amount_paise,
        "currency": order.currency,
        "key_id": settings.RAZORPAY_KEY_ID,
        "is_simulated": is_simulated,
    }


@transaction.atomic
def mark_payment_captured(
    *,
    payment: Payment,
    provider_payment_id: str,
    signature: str = "",
    method: str = "upi",
    source: str = "verify",
    event_id: str | None = None,
    request=None,
) -> Payment:
    """Idempotently capture a payment and confirm the associated order."""
    payment = Payment.objects.select_for_update().select_related("order").get(pk=payment.pk)
    if payment.status == Payment.Status.CAPTURED:
        return payment

    payment.provider_payment_id = provider_payment_id
    payment.provider_signature = signature
    payment.method = method or payment.method
    payment.status = Payment.Status.CAPTURED
    payment.save(
        update_fields=[
            "provider_payment_id",
            "provider_signature",
            "method",
            "status",
            "updated_at",
        ]
    )

    order = Order.objects.select_for_update().get(pk=payment.order_id)
    prev_status = order.status
    order.payment_status = Order.PaymentStatus.PAID
    if order.status == Order.Status.PENDING_PAYMENT:
        order.status = Order.Status.CONFIRMED
        order.confirmed_at = timezone.now()
    order.assign_invoice_number()
    order.save(
        update_fields=[
            "payment_status",
            "status",
            "confirmed_at",
            "invoice_number",
            "updated_at",
        ]
    )

    commit_order_stock(order, actor=order.user)

    if prev_status != order.status:
        OrderStatusHistory.objects.create(
            order=order,
            from_status=prev_status,
            to_status=order.status,
            note=f"Payment captured via Razorpay ({provider_payment_id})",
            actor=order.user,
        )

    evt_id = event_id or f"verify_{provider_payment_id}"
    PaymentEvent.objects.get_or_create(
        event_id=evt_id,
        defaults={
            "payment": payment,
            "event_type": "payment.captured",
            "source": source,
            "signature_valid": True,
            "processed": True,
            "payload": {
                "order_number": order.order_number,
                "provider_order_id": payment.provider_order_id,
                "provider_payment_id": provider_payment_id,
                "amount": str(payment.amount),
            },
        },
    )

    notify_user(
        user=order.user,
        title=f"Order {order.order_number} confirmed",
        message=f"Thank you! We received your payment of ₹{order.total_amount:,.2f} for order {order.order_number}.",
        category=Notification.Category.PAYMENT,
        link=f"/account/orders/{order.order_number}",
        send_email=True,
    )

    log_audit_event(
        action="payment.captured",
        resource_type="payment",
        resource_id=str(payment.id),
        description=f"Payment captured for {order.order_number}",
        changes={"provider_payment_id": provider_payment_id, "source": source},
        actor=order.user,
        request=request,
    )
    return payment


@transaction.atomic
def mark_payment_failed(
    *,
    payment: Payment,
    reason: str = "Payment failed or was cancelled.",
    code: str = "PAYMENT_FAILED",
    event_id: str | None = None,
    source: str = "verify",
) -> Payment:
    payment = Payment.objects.select_for_update().select_related("order").get(pk=payment.pk)
    if payment.status == Payment.Status.CAPTURED:
        return payment
    payment.status = Payment.Status.FAILED
    payment.failure_code = code[:80]
    payment.failure_reason = reason
    payment.save(update_fields=["status", "failure_code", "failure_reason", "updated_at"])

    order = Order.objects.select_for_update().get(pk=payment.order_id)
    if order.payment_status != Order.PaymentStatus.PAID:
        order.payment_status = Order.PaymentStatus.FAILED
        order.save(update_fields=["payment_status", "updated_at"])

    if event_id:
        PaymentEvent.objects.get_or_create(
            event_id=event_id,
            defaults={
                "payment": payment,
                "event_type": "payment.failed",
                "source": source,
                "signature_valid": True,
                "processed": True,
                "payload": {"reason": reason, "code": code},
            },
        )
    return payment


@transaction.atomic
def initiate_refund(
    *,
    order: Order,
    amount: Decimal,
    reason: str,
    actor=None,
    request=None,
) -> Refund:
    payment = (
        Payment.objects.select_for_update()
        .filter(
            order=order,
            status__in=[Payment.Status.CAPTURED, Payment.Status.PARTIALLY_REFUNDED],
        )
        .first()
    )
    if not payment:
        raise ValueError("No captured payment found for this order.")

    already_refunded = sum(
        r.amount
        for r in payment.refunds.filter(status__in=[Refund.Status.PENDING, Refund.Status.PROCESSED])
    )
    remaining = payment.amount - already_refunded
    if amount <= 0 or amount > remaining:
        raise ValueError(f"Refund amount must be between ₹0.01 and ₹{remaining:,.2f}.")

    provider_refund_id = None
    refund_status = Refund.Status.PROCESSED

    if not payment.is_simulated and is_razorpay_live_configured() and payment.provider == Payment.Provider.RAZORPAY:
        import razorpay

        client = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))
        rzp_refund = client.payment.refund(
            payment.provider_payment_id,
            {
                "amount": int((amount * Decimal("100")).quantize(Decimal("1"))),
                "notes": {"reason": reason, "order_number": order.order_number},
            },
        )
        provider_refund_id = rzp_refund.get("id")
    else:
        provider_refund_id = f"rfnd_test_{secrets.token_hex(6)}"

    refund = Refund.objects.create(
        order=order,
        payment=payment,
        provider_refund_id=provider_refund_id,
        amount=amount,
        reason=reason[:255],
        status=refund_status,
        initiated_by=actor,
    )

    total_refunded = already_refunded + amount
    if total_refunded >= payment.amount:
        payment.status = Payment.Status.REFUNDED
        order.payment_status = Order.PaymentStatus.REFUNDED
        prev = order.status
        order.status = Order.Status.REFUNDED
        OrderStatusHistory.objects.create(
            order=order,
            from_status=prev,
            to_status=order.status,
            note=f"Full refund processed: ₹{amount:,.2f} ({provider_refund_id})",
            actor=actor,
        )
    else:
        payment.status = Payment.Status.PARTIALLY_REFUNDED
        order.payment_status = Order.PaymentStatus.PARTIALLY_REFUNDED

    payment.save(update_fields=["status", "updated_at"])
    order.save(update_fields=["payment_status", "status", "updated_at"])

    notify_user(
        user=order.user,
        title=f"Refund initiated for {order.order_number}",
        message=f"A refund of ₹{amount:,.2f} has been processed for order {order.order_number}. Reference: {provider_refund_id}",
        category=Notification.Category.RETURN,
        link=f"/account/orders/{order.order_number}",
        send_email=True,
    )
    log_audit_event(
        action="payment.refund_processed",
        resource_type="refund",
        resource_id=str(refund.id),
        description=f"Refund ₹{amount:,.2f} for {order.order_number}",
        changes={"provider_refund_id": provider_refund_id, "reason": reason},
        actor=actor,
        request=request,
    )
    return refund

from datetime import timedelta
import pytest
from django.core.management import call_command
from django.test import override_settings
from django.utils import timezone
from apps.accounts.models import OneTimeToken
from apps.inventory.models import Inventory, StockReservation
from apps.orders.models import Order
from apps.payments.models import Payment
from apps.payments.services import verify_razorpay_signature
from apps.promotions.models import CouponUsage


@pytest.mark.django_db
def test_csrf_cookie_endpoint_and_cors_header_config(api_client):
    res = api_client.get("/api/v1/auth/csrf/")
    assert res.status_code == 200
    assert "csrftoken" in res.cookies

    from django.conf import settings

    assert "x-cart-session" in [h.lower() for h in settings.CORS_ALLOW_HEADERS]
    assert settings.ALLOW_LIVE_PAYMENTS is False
    assert settings.RAZORPAY_MODE == "test"


@pytest.mark.django_db
def test_razorpay_signature_fails_closed_when_secret_missing():
    with override_settings(RAZORPAY_KEY_SECRET=""):
        assert verify_razorpay_signature("order_123", "pay_456", "any_sig") is False

    with override_settings(RAZORPAY_KEY_SECRET="replace_with_razorpay_test_secret"):
        assert verify_razorpay_signature("order_123", "pay_456", "any_sig") is False


@pytest.mark.django_db
def test_verify_endpoint_rejects_simulated_payment_order(
    api_client, customer_user, buyer_address, sample_product, store_config
):
    _, variant = sample_product
    api_client.force_authenticate(user=customer_user)
    api_client.post(
        "/api/v1/cart/items/", {"variant_id": str(variant.id), "quantity": 1}, format="json"
    )
    chk = api_client.post(
        "/api/v1/orders/checkout/",
        {"shipping_address_id": str(buyer_address.id), "payment_method": "razorpay"},
        format="json",
    )
    assert chk.status_code == 201
    rzp_order_id = chk.data["razorpay"]["razorpay_order_id"]

    # Default test payment has is_simulated=True because unit_test key is not live-configured
    res = api_client.post(
        "/api/v1/payments/razorpay/verify/",
        {
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": "pay_fake_001",
            "razorpay_signature": "deadbeef",
        },
        format="json",
    )
    assert res.status_code == 400
    assert "simulated" in str(res.data).lower()


@pytest.mark.django_db
def test_simulate_test_payment_and_cancel_auto_refund_restores_coupon_and_stock(
    api_client, customer_user, buyer_address, sample_product, welcome_coupon, store_config
):
    _, variant = sample_product
    api_client.force_authenticate(user=customer_user)
    api_client.post(
        "/api/v1/cart/items/", {"variant_id": str(variant.id), "quantity": 1}, format="json"
    )
    api_client.post("/api/v1/cart/coupon/", {"code": welcome_coupon.code}, format="json")

    chk = api_client.post(
        "/api/v1/orders/checkout/",
        {"shipping_address_id": str(buyer_address.id), "payment_method": "razorpay"},
        format="json",
    )
    assert chk.status_code == 201
    order_number = chk.data["order"]["order_number"]
    rzp_order_id = chk.data["razorpay"]["razorpay_order_id"]

    welcome_coupon.refresh_from_db()
    assert welcome_coupon.used_count == 1
    assert CouponUsage.objects.filter(order_number=order_number).count() == 1

    sim = api_client.post(
        "/api/v1/payments/razorpay/simulate-test/",
        {"razorpay_order_id": rzp_order_id, "outcome": "success", "method": "upi"},
        format="json",
    )
    assert sim.status_code == 200
    inv = Inventory.objects.get(variant=variant)
    assert inv.quantity_on_hand == 4
    assert inv.quantity_reserved == 0

    cancel = api_client.post(
        f"/api/v1/orders/{order_number}/cancel/",
        {"reason": "Customer cancelled after payment"},
        format="json",
    )
    assert cancel.status_code == 200

    order = Order.objects.get(order_number=order_number)
    payment = Payment.objects.get(order=order)
    inv.refresh_from_db()
    welcome_coupon.refresh_from_db()

    assert inv.quantity_on_hand == 5
    assert welcome_coupon.used_count == 0
    assert CouponUsage.objects.filter(order_number=order_number).count() == 0
    assert payment.status == Payment.Status.REFUNDED
    assert order.payment_status == Order.PaymentStatus.REFUNDED
    assert order.status == Order.Status.REFUNDED
    assert order.refunds.filter(amount=order.total_amount).exists()


@pytest.mark.django_db
def test_release_expired_reservations_command(
    api_client, customer_user, buyer_address, sample_product, store_config
):
    _, variant = sample_product
    api_client.force_authenticate(user=customer_user)
    api_client.post(
        "/api/v1/cart/items/", {"variant_id": str(variant.id), "quantity": 2}, format="json"
    )
    chk = api_client.post(
        "/api/v1/orders/checkout/",
        {"shipping_address_id": str(buyer_address.id), "payment_method": "razorpay"},
        format="json",
    )
    assert chk.status_code == 201
    inv = Inventory.objects.get(variant=variant)
    assert inv.quantity_reserved == 2
    assert inv.quantity_available == 3

    # Expire reservation artificially
    StockReservation.objects.update(expires_at=timezone.now() - timedelta(minutes=5))
    call_command("release_expired_reservations")

    inv.refresh_from_db()
    assert inv.quantity_reserved == 0
    assert inv.quantity_available == 5
    assert StockReservation.objects.filter(status=StockReservation.Status.EXPIRED).count() == 1


@pytest.mark.django_db
def test_verify_email_token_workflow(api_client, customer_user):
    import hashlib
    import secrets

    customer_user.email_verified = False
    customer_user.save(update_fields=["email_verified"])
    raw = secrets.token_urlsafe(24)
    OneTimeToken.objects.create(
        user=customer_user,
        purpose=OneTimeToken.Purpose.EMAIL_VERIFY,
        token_hash=hashlib.sha256(raw.encode("utf-8")).hexdigest(),
        expires_at=timezone.now() + timedelta(hours=24),
    )

    ok = api_client.post("/api/v1/auth/verify-email/", {"token": raw}, format="json")
    assert ok.status_code == 200
    customer_user.refresh_from_db()
    assert customer_user.email_verified is True

    # Token cannot be reused
    reuse = api_client.post("/api/v1/auth/verify-email/", {"token": raw}, format="json")
    assert reuse.status_code == 400


@pytest.mark.django_db
def test_rzp_live_key_blocked_when_live_mode_not_approved():
    from apps.payments.services import is_razorpay_live_configured

    with override_settings(
        RAZORPAY_KEY_ID="rzp_live_abcdef123456",
        RAZORPAY_KEY_SECRET="some_secret_value_1234",
        ALLOW_LIVE_PAYMENTS=False,
    ):
        assert is_razorpay_live_configured() is False

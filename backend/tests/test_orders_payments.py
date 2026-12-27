import hashlib
import hmac
import json
import pytest
from django.conf import settings
from apps.inventory.models import Inventory
from apps.orders.models import Order
from apps.payments.models import Payment, PaymentEvent
from apps.payments.services import compute_payment_signature


@pytest.mark.django_db
def test_cod_checkout_inventory_deduction_and_invoice(
    api_client, customer_user, buyer_address, sample_product, store_config
):
    _, variant = sample_product
    api_client.force_authenticate(user=customer_user)
    api_client.post(
        "/api/v1/cart/items/", {"variant_id": str(variant.id), "quantity": 2}, format="json"
    )

    res = api_client.post(
        "/api/v1/orders/checkout/",
        {
            "shipping_address_id": str(buyer_address.id),
            "shipping_method": "standard",
            "payment_method": "cod",
        },
        format="json",
    )
    assert res.status_code == 201
    order_number = res.data["order"]["order_number"]
    assert res.data["order"]["status"] == "confirmed"

    inv = Inventory.objects.get(variant=variant)
    assert inv.quantity_on_hand == 3
    assert inv.quantity_reserved == 0

    # Invoice PDF download works
    pdf = api_client.get(f"/api/v1/orders/{order_number}/invoice/")
    assert pdf.status_code == 200
    assert pdf["Content-Type"] == "application/pdf"
    assert pdf.content.startswith(b"%PDF")

    # Cancellation restocks inventory
    cancel = api_client.post(f"/api/v1/orders/{order_number}/cancel/", {"reason": "Changed mind"}, format="json")
    assert cancel.status_code == 200
    inv.refresh_from_db()
    assert inv.quantity_on_hand == 5


@pytest.mark.django_db
def test_razorpay_signature_verification_and_tamper_rejection(
    api_client, customer_user, buyer_address, sample_product, store_config
):
    _, variant = sample_product
    api_client.force_authenticate(user=customer_user)
    api_client.post(
        "/api/v1/cart/items/", {"variant_id": str(variant.id), "quantity": 1}, format="json"
    )

    chk = api_client.post(
        "/api/v1/orders/checkout/",
        {
            "shipping_address_id": str(buyer_address.id),
            "shipping_method": "standard",
            "payment_method": "razorpay",
        },
        format="json",
    )
    assert chk.status_code == 201
    order_number = chk.data["order"]["order_number"]
    rzp_order_id = chk.data["razorpay"]["razorpay_order_id"]

    # Stock is reserved while payment is pending
    inv = Inventory.objects.get(variant=variant)
    assert inv.quantity_on_hand == 5
    assert inv.quantity_reserved == 1
    assert inv.quantity_available == 4

    # Switch order to non-simulated to test the real Razorpay verify endpoint directly
    Payment.objects.filter(provider_order_id=rzp_order_id).update(is_simulated=False)

    # Forged signature MUST be rejected
    bad_verify = api_client.post(
        "/api/v1/payments/razorpay/verify/",
        {
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": "pay_fake_001",
            "razorpay_signature": "deadbeef" * 8,
        },
        format="json",
    )
    assert bad_verify.status_code == 400
    order = Order.objects.get(order_number=order_number)
    assert order.payment_status == Order.PaymentStatus.FAILED

    # Valid server-computed signature succeeds
    valid_sig = compute_payment_signature(
        rzp_order_id, "pay_valid_001", settings.RAZORPAY_KEY_SECRET
    )
    ok_verify = api_client.post(
        "/api/v1/payments/razorpay/verify/",
        {
            "razorpay_order_id": rzp_order_id,
            "razorpay_payment_id": "pay_valid_001",
            "razorpay_signature": valid_sig,
        },
        format="json",
    )
    assert ok_verify.status_code == 200
    order.refresh_from_db()
    assert order.payment_status == Order.PaymentStatus.PAID
    assert order.status == Order.Status.CONFIRMED
    inv.refresh_from_db()
    assert inv.quantity_on_hand == 4
    assert inv.quantity_reserved == 0


@pytest.mark.django_db
def test_webhook_signature_and_idempotency(
    api_client, customer_user, admin_user, buyer_address, sample_product, store_config
):
    _, variant = sample_product
    api_client.force_authenticate(user=customer_user)
    api_client.post(
        "/api/v1/cart/items/", {"variant_id": str(variant.id), "quantity": 1}, format="json"
    )
    chk = api_client.post(
        "/api/v1/orders/checkout/",
        {
            "shipping_address_id": str(buyer_address.id),
            "shipping_method": "standard",
            "payment_method": "razorpay",
        },
        format="json",
    )
    rzp_order_id = chk.data["razorpay"]["razorpay_order_id"]

    payload = {
        "event": "payment.captured",
        "event_id": "evt_unique_12345",
        "payload": {
            "payment": {
                "entity": {
                    "id": "pay_webhook_123",
                    "order_id": rzp_order_id,
                    "method": "upi",
                }
            }
        },
    }
    raw = json.dumps(payload).encode("utf-8")

    # Reject invalid webhook signature
    api_client.force_authenticate(user=None)
    bad = api_client.post(
        "/api/v1/payments/razorpay/webhook/",
        data=raw,
        content_type="application/json",
        HTTP_X_RAZORPAY_SIGNATURE="invalid",
    )
    assert bad.status_code == 400

    # Accept valid webhook signature
    sig = hmac.new(settings.RAZORPAY_WEBHOOK_SECRET.encode("utf-8"), raw, hashlib.sha256).hexdigest()
    first = api_client.post(
        "/api/v1/payments/razorpay/webhook/",
        data=raw,
        content_type="application/json",
        HTTP_X_RAZORPAY_SIGNATURE=sig,
    )
    assert first.status_code == 200
    assert first.data["status"] == "ok"

    # Duplicate webhook is idempotently ignored
    second = api_client.post(
        "/api/v1/payments/razorpay/webhook/",
        data=raw,
        content_type="application/json",
        HTTP_X_RAZORPAY_SIGNATURE=sig,
    )
    assert second.status_code == 200
    assert second.data["status"] == "duplicate_ignored"
    assert PaymentEvent.objects.filter(event_id="evt_unique_12345").count() == 1

    # Admin can process a refund
    payment = Payment.objects.get(provider_order_id=rzp_order_id)
    api_client.force_authenticate(user=admin_user)
    refund = api_client.post(
        f"/api/v1/admin/payments/{payment.id}/refund/",
        {"amount": str(payment.amount), "reason": "Customer requested refund"},
        format="json",
    )
    assert refund.status_code == 201
    payment.refresh_from_db()
    assert payment.status == Payment.Status.REFUNDED


@pytest.mark.django_db
def test_idor_customer_cannot_view_other_customers_order(
    api_client, customer_user, other_customer, buyer_address, sample_product, store_config
):
    _, variant = sample_product
    api_client.force_authenticate(user=customer_user)
    api_client.post("/api/v1/cart/items/", {"variant_id": str(variant.id), "quantity": 1}, format="json")
    chk = api_client.post(
        "/api/v1/orders/checkout/",
        {"shipping_address_id": str(buyer_address.id), "payment_method": "cod"},
        format="json",
    )
    order_number = chk.data["order"]["order_number"]

    api_client.force_authenticate(user=other_customer)
    res = api_client.get(f"/api/v1/orders/{order_number}/")
    assert res.status_code == 404
    cancel = api_client.post(f"/api/v1/orders/{order_number}/cancel/", format="json")
    assert cancel.status_code == 404

import pytest
from apps.accounts.models import Role, User, UserSession
from apps.accounts.security import get_totp_code
from apps.payments.models import Payment


@pytest.mark.django_db
def test_mfa_totp_setup_login_challenge_backup_code_and_disable(api_client, customer_user):
    # Login initially succeeds without MFA
    login = api_client.post(
        "/api/v1/auth/login/",
        {"email": customer_user.email, "password": "StrongPassword!123"},
        format="json",
    )
    assert login.status_code == 200
    assert "access" in login.data

    # Start MFA setup
    api_client.force_authenticate(user=customer_user)
    setup = api_client.post("/api/v1/auth/mfa/setup/")
    assert setup.status_code == 200
    secret = setup.data["secret"]
    backup_codes = setup.data["backup_codes"]
    assert len(backup_codes) == 8
    assert setup.data["otpauth_uri"].startswith("otpauth://totp/")

    # Sensitive MFA secret is NEVER leaked via /auth/me/
    me = api_client.get("/api/v1/auth/me/")
    assert "mfa_secret" not in me.data
    assert "mfa_backup_codes" not in me.data

    # Bad TOTP code rejected
    bad_verify = api_client.post("/api/v1/auth/mfa/verify-setup/", {"code": "000000"}, format="json")
    assert bad_verify.status_code == 400

    # Valid TOTP enables MFA
    ok_verify = api_client.post(
        "/api/v1/auth/mfa/verify-setup/", {"code": get_totp_code(secret)}, format="json"
    )
    assert ok_verify.status_code == 200
    customer_user.refresh_from_db()
    assert customer_user.mfa_enabled is True

    # Logout and login again: MUST require MFA challenge without issuing JWT yet
    api_client.force_authenticate(user=None)
    challenge = api_client.post(
        "/api/v1/auth/login/",
        {"email": customer_user.email, "password": "StrongPassword!123"},
        format="json",
    )
    assert challenge.status_code == 200
    assert challenge.data["mfa_required"] is True
    assert "access" not in challenge.data
    mfa_token = challenge.data["mfa_token"]

    # Invalid challenge code rejected
    bad_ch = api_client.post(
        "/api/v1/auth/mfa/challenge/",
        {"mfa_token": mfa_token, "code": "999999"},
        format="json",
    )
    assert bad_ch.status_code == 401

    # Single-use backup code works ONCE
    ok_ch = api_client.post(
        "/api/v1/auth/mfa/challenge/",
        {"mfa_token": mfa_token, "code": backup_codes[0]},
        format="json",
    )
    assert ok_ch.status_code == 200
    assert "access" in ok_ch.data
    assert ok_ch.data["used_backup_code"] is True

    # Backup code cannot be reused on a fresh challenge
    challenge2 = api_client.post(
        "/api/v1/auth/login/",
        {"email": customer_user.email, "password": "StrongPassword!123"},
        format="json",
    )
    reuse = api_client.post(
        "/api/v1/auth/mfa/challenge/",
        {"mfa_token": challenge2.data["mfa_token"], "code": backup_codes[0]},
        format="json",
    )
    assert reuse.status_code == 401

    # Disable MFA requires password + valid code
    api_client.force_authenticate(user=customer_user)
    disabled = api_client.post(
        "/api/v1/auth/mfa/disable/",
        {"password": "StrongPassword!123", "code": get_totp_code(secret)},
        format="json",
    )
    assert disabled.status_code == 200
    customer_user.refresh_from_db()
    assert customer_user.mfa_enabled is False


@pytest.mark.django_db
def test_session_listing_and_remote_revocation(api_client, customer_user):
    login = api_client.post(
        "/api/v1/auth/login/",
        {"email": customer_user.email, "password": "StrongPassword!123"},
        format="json",
        HTTP_USER_AGENT="Mozilla/5.0 (Windows NT 10.0) Chrome/120.0",
    )
    assert login.status_code == 200
    refresh_token = login.data["refresh"]

    api_client.force_authenticate(user=customer_user)
    sessions = api_client.get("/api/v1/auth/sessions/")
    assert sessions.status_code == 200
    assert len(sessions.data) == 1
    assert "Chrome on Windows" in sessions.data[0]["device_label"]
    session_id = sessions.data[0]["id"]

    # Revoke the session
    rev = api_client.post(f"/api/v1/auth/sessions/{session_id}/revoke/")
    assert rev.status_code == 200
    assert UserSession.objects.get(id=session_id).is_revoked is True

    # Revoked refresh token cannot mint a new access token
    api_client.force_authenticate(user=None)
    ref = api_client.post("/api/v1/auth/refresh/", {"refresh": refresh_token}, format="json")
    assert ref.status_code == 401


@pytest.mark.django_db
def test_granular_rbac_separates_manager_staff_and_strict_admin(
    api_client, customer_user, buyer_address, sample_product, admin_user, store_config
):
    manager = User.objects.create_user(
        email="manager@example.com",
        password="StrongPassword!123",
        first_name="Manager",
        role=Role.MANAGER,
    )
    staff = User.objects.create_user(
        email="staff@example.com",
        password="StrongPassword!123",
        first_name="Staff",
        role=Role.STAFF,
    )

    # Create a captured payment so we can test refund RBAC
    _, variant = sample_product
    api_client.force_authenticate(user=customer_user)
    api_client.post("/api/v1/cart/items/", {"variant_id": str(variant.id), "quantity": 1}, format="json")
    chk = api_client.post(
        "/api/v1/orders/checkout/",
        {"shipping_address_id": str(buyer_address.id), "payment_method": "razorpay"},
        format="json",
    )
    payment = Payment.objects.get(provider_order_id=chk.data["razorpay"]["razorpay_order_id"])
    payment.status = Payment.Status.CAPTURED
    payment.save(update_fields=["status"])

    # Staff & Manager are BLOCKED from strict-admin endpoints (audit logs, role change, refunds)
    for low_priv_user in (staff, manager):
        api_client.force_authenticate(user=low_priv_user)
        assert api_client.get("/api/v1/admin/audit-logs/").status_code == 403
        assert (
            api_client.patch(
                f"/api/v1/admin/customers/{customer_user.id}/",
                {"role": Role.ADMIN},
                format="json",
            ).status_code
            == 403
        )
        assert (
            api_client.post(
                f"/api/v1/admin/payments/{payment.id}/refund/",
                {"amount": str(payment.amount), "reason": "Unauthorized attempt"},
                format="json",
            ).status_code
            == 403
        )

    # Strict Admin IS allowed
    api_client.force_authenticate(user=admin_user)
    assert api_client.get("/api/v1/admin/audit-logs/").status_code == 200


@pytest.mark.django_db
def test_password_history_blocks_recent_reuse(api_client, customer_user):
    api_client.force_authenticate(user=customer_user)
    # Cannot reuse current password
    same = api_client.post(
        "/api/v1/auth/change-password/",
        {
            "current_password": "StrongPassword!123",
            "new_password": "StrongPassword!123",
            "new_password_confirm": "StrongPassword!123",
        },
        format="json",
    )
    assert same.status_code == 400

    # Change to a new password
    ok = api_client.post(
        "/api/v1/auth/change-password/",
        {
            "current_password": "StrongPassword!123",
            "new_password": "SecondPassword!456",
            "new_password_confirm": "SecondPassword!456",
        },
        format="json",
    )
    assert ok.status_code == 200

    # Cannot immediately revert to the previous password
    reuse = api_client.post(
        "/api/v1/auth/change-password/",
        {
            "current_password": "SecondPassword!456",
            "new_password": "StrongPassword!123",
            "new_password_confirm": "StrongPassword!123",
        },
        format="json",
    )
    assert reuse.status_code == 400


@pytest.mark.django_db
def test_security_headers_present_on_api_responses(api_client):
    res = api_client.get("/api/v1/health/")
    assert res.status_code == 200
    assert "Content-Security-Policy" in res
    assert "checkout.razorpay.com" in res["Content-Security-Policy"]
    assert res["Permissions-Policy"] == "camera=(), microphone=(), geolocation=()"
    assert res["Cross-Origin-Opener-Policy"] == "same-origin-allow-popups"
    assert res["X-Content-Type-Options"] == "nosniff"
    assert res["X-Frame-Options"] == "DENY"


@pytest.mark.django_db
def test_admin_csv_exports_rbac_and_formula_injection_protection(
    api_client, customer_user, admin_user, buyer_address, sample_product, store_config
):
    # Customers are blocked
    api_client.force_authenticate(user=customer_user)
    assert api_client.get("/api/v1/admin/analytics/export/orders/").status_code == 403
    assert api_client.get("/api/v1/admin/analytics/export/inventory/").status_code == 403
    assert api_client.get("/api/v1/admin/analytics/export/customers/").status_code == 403

    # Inject a formula payload in customer name and verify neutralization
    customer_user.first_name = "=CMD|' /C calc'!A0"
    customer_user.save(update_fields=["first_name"])

    api_client.force_authenticate(user=admin_user)
    orders_csv = api_client.get("/api/v1/admin/analytics/export/orders/")
    assert orders_csv.status_code == 200
    assert "text/csv" in orders_csv["Content-Type"]

    inv_csv = api_client.get("/api/v1/admin/analytics/export/inventory/")
    assert inv_csv.status_code == 200
    assert "TEST-AUD-1-BLK" in inv_csv.content.decode("utf-8")

    cust_csv = api_client.get("/api/v1/admin/analytics/export/customers/")
    assert cust_csv.status_code == 200
    decoded = cust_csv.content.decode("utf-8")
    assert "'=CMD|' /C calc'!A0" in decoded

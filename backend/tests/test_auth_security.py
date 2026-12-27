import pytest
from apps.accounts.models import OneTimeToken


@pytest.mark.django_db
def test_register_and_login_flow(api_client):
    reg = api_client.post(
        "/api/v1/auth/register/",
        {
            "email": "newuser@example.com",
            "first_name": "Riya",
            "last_name": "Verma",
            "password": "ComplexPassword!99",
            "password_confirm": "ComplexPassword!99",
        },
        format="json",
    )
    assert reg.status_code == 201
    assert "access" in reg.data
    assert reg.data["user"]["role"] == "customer"
    assert OneTimeToken.objects.filter(purpose=OneTimeToken.Purpose.EMAIL_VERIFY).exists()

    # Mass assignment protection: cannot elevate role on registration
    assert reg.data["user"]["is_admin_role"] is False

    login = api_client.post(
        "/api/v1/auth/login/",
        {"email": "newuser@example.com", "password": "ComplexPassword!99"},
        format="json",
    )
    assert login.status_code == 200
    assert "access" in login.data


@pytest.mark.django_db
def test_account_lockout_after_failed_attempts(api_client, customer_user):
    for _ in range(5):
        res = api_client.post(
            "/api/v1/auth/login/",
            {"email": customer_user.email, "password": "WrongPassword!1"},
            format="json",
        )
        assert res.status_code == 401

    locked = api_client.post(
        "/api/v1/auth/login/",
        {"email": customer_user.email, "password": "StrongPassword!123"},
        format="json",
    )
    assert locked.status_code == 429


@pytest.mark.django_db
def test_admin_endpoints_reject_customers_and_anonymous(api_client, customer_user, admin_user):
    assert api_client.get("/api/v1/admin/analytics/overview/").status_code == 401
    assert api_client.get("/api/v1/admin/orders/").status_code == 401

    api_client.force_authenticate(user=customer_user)
    assert api_client.get("/api/v1/admin/analytics/overview/").status_code == 403
    assert api_client.get("/api/v1/admin/products/").status_code == 403
    assert api_client.get("/api/v1/admin/customers/").status_code == 403

    api_client.force_authenticate(user=admin_user)
    assert api_client.get("/api/v1/admin/analytics/overview/").status_code == 200
    assert api_client.get("/api/v1/admin/orders/").status_code == 200


@pytest.mark.django_db
def test_forgot_password_does_not_enumerate_users(api_client, customer_user):
    existing = api_client.post(
        "/api/v1/auth/forgot-password/", {"email": customer_user.email}, format="json"
    )
    missing = api_client.post(
        "/api/v1/auth/forgot-password/", {"email": "nobody@example.com"}, format="json"
    )
    assert existing.status_code == 200
    assert missing.status_code == 200
    assert existing.data == missing.data


@pytest.mark.django_db
def test_profile_cannot_escalate_role(api_client, customer_user):
    api_client.force_authenticate(user=customer_user)
    res = api_client.patch(
        "/api/v1/auth/me/",
        {"first_name": "Updated", "role": "admin", "is_staff": True},
        format="json",
    )
    assert res.status_code == 200
    customer_user.refresh_from_db()
    assert customer_user.first_name == "Updated"
    assert customer_user.role == "customer"
    assert customer_user.is_staff is False

import pytest


@pytest.mark.django_db
def test_product_listing_filter_search_and_detail(api_client, sample_product):
    product, _ = sample_product
    res = api_client.get("/api/v1/products/")
    assert res.status_code == 200
    assert res.data["count"] == 1

    filtered = api_client.get("/api/v1/products/?category=audio&min_price=1000&max_price=6000")
    assert filtered.status_code == 200
    assert filtered.data["count"] == 1

    no_match = api_client.get("/api/v1/products/?min_price=9999")
    assert no_match.data["count"] == 0

    detail = api_client.get(f"/api/v1/products/{product.slug}/")
    assert detail.status_code == 200
    assert detail.data["name"] == "Test Headphones"
    assert len(detail.data["variants"]) == 1


@pytest.mark.django_db
def test_cart_operations_coupon_and_stock_validation(api_client, customer_user, sample_product, welcome_coupon):
    _, variant = sample_product
    api_client.force_authenticate(user=customer_user)

    # Exceeding stock is blocked
    bad = api_client.post(
        "/api/v1/cart/items/",
        {"variant_id": str(variant.id), "quantity": 10},
        format="json",
    )
    assert bad.status_code == 400

    # Valid add
    added = api_client.post(
        "/api/v1/cart/items/",
        {"variant_id": str(variant.id), "quantity": 2},
        format="json",
    )
    assert added.status_code == 200
    assert added.data["total_items"] == 2
    assert added.data["subtotal"] == "10000.00"

    # Apply WELCOME10 coupon (10% off 10,000 = 1,000)
    coup = api_client.post("/api/v1/cart/coupon/", {"code": "WELCOME10"}, format="json")
    assert coup.status_code == 200
    assert coup.data["discount_amount"] == "1000.00"
    assert coup.data["tax_amount"] == "1620.00"  # 18% of 9000
    assert coup.data["total_amount"] == "10620.00"  # free shipping >= 2999


@pytest.mark.django_db
def test_wishlist_and_review_submission(api_client, customer_user, sample_product):
    product, _ = sample_product
    api_client.force_authenticate(user=customer_user)

    w = api_client.post("/api/v1/wishlist/", {"product_id": str(product.id)}, format="json")
    assert w.status_code == 201

    wl = api_client.get("/api/v1/wishlist/")
    assert len(wl.data) == 1

    rev = api_client.post(
        f"/api/v1/products/{product.slug}/reviews/",
        {"rating": 5, "title": "Superb sound", "comment": "Crystal clear studio audio."},
        format="json",
    )
    assert rev.status_code == 201
    product.refresh_from_db()
    assert product.review_count == 1
    assert float(product.average_rating) == 5.0

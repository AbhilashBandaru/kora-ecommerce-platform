from decimal import Decimal
import pytest
from rest_framework.test import APIClient
from apps.accounts.models import Address, CustomerProfile, Role, User
from apps.catalog.models import Category, Product, ProductImage, ProductVariant
from apps.inventory.models import Inventory
from apps.promotions.models import Coupon, StoreConfig


@pytest.fixture
def api_client():
    return APIClient()


@pytest.fixture
def store_config(db):
    return StoreConfig.get_solo()


@pytest.fixture
def customer_user(db):
    user = User.objects.create_user(
        email="buyer@example.com",
        password="StrongPassword!123",
        first_name="Buyer",
        last_name="One",
        role=Role.CUSTOMER,
        email_verified=True,
    )
    CustomerProfile.objects.create(user=user)
    return user


@pytest.fixture
def other_customer(db):
    user = User.objects.create_user(
        email="other@example.com",
        password="StrongPassword!123",
        first_name="Other",
        role=Role.CUSTOMER,
    )
    CustomerProfile.objects.create(user=user)
    return user


@pytest.fixture
def admin_user(db):
    user = User.objects.create_superuser(
        email="admin@example.com",
        password="AdminPassword!123",
        first_name="Admin",
    )
    CustomerProfile.objects.create(user=user)
    return user


@pytest.fixture
def buyer_address(customer_user):
    return Address.objects.create(
        user=customer_user,
        label="Home",
        recipient_name="Buyer One",
        phone="+919876543210",
        line1="12 MG Road",
        city="Bengaluru",
        state="Karnataka",
        postal_code="560001",
        country="India",
        is_default_shipping=True,
    )


@pytest.fixture
def sample_product(db):
    cat = Category.objects.create(name="Audio", slug="audio", is_active=True)
    product = Product.objects.create(
        name="Test Headphones",
        slug="test-headphones",
        sku_prefix="TEST-AUD-1",
        brand="KORA",
        category=cat,
        short_description="Studio wireless headphones",
        description="Crisp acoustics and ANC.",
        base_price=Decimal("5000.00"),
        tax_rate=Decimal("18.00"),
        hsn_code="8518",
        is_active=True,
        is_featured=True,
    )
    ProductImage.objects.create(
        product=product, image_url="https://example.com/hp.jpg", is_primary=True
    )
    variant = ProductVariant.objects.create(
        product=product,
        sku="TEST-AUD-1-BLK",
        name="Obsidian",
        color="Black",
        color_hex="#111111",
        price=Decimal("5000.00"),
        is_default=True,
        is_active=True,
    )
    Inventory.objects.create(variant=variant, quantity_on_hand=5, low_stock_threshold=2)
    return product, variant


@pytest.fixture
def welcome_coupon(db):
    return Coupon.objects.create(
        code="WELCOME10",
        title="10% Off",
        discount_type=Coupon.DiscountType.PERCENTAGE,
        discount_value=Decimal("10.00"),
        min_order_amount=Decimal("1000.00"),
        max_discount_amount=Decimal("1000.00"),
        usage_limit=50,
        per_user_limit=1,
    )

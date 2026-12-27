from django.db import transaction
from rest_framework import permissions, serializers, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView
from apps.catalog.models import Product, ProductVariant
from apps.catalog.serializers import ProductListSerializer
from apps.orders.services import calculate_cart_pricing
from .models import Cart, CartItem, RecentlyViewed, WishlistItem


def get_or_create_cart(request) -> Cart:
    if request.user and request.user.is_authenticated:
        cart, _ = Cart.objects.get_or_create(user=request.user)
        # Merge guest cart if present
        guest_key = request.headers.get("X-Cart-Session") or request.COOKIES.get("cart_session")
        if guest_key:
            guest_cart = Cart.objects.filter(session_key=guest_key, user__isnull=True).first()
            if guest_cart and guest_cart.id != cart.id:
                with transaction.atomic():
                    for g_item in guest_cart.items.all():
                        existing = CartItem.objects.filter(
                            cart=cart,
                            variant=g_item.variant,
                            saved_for_later=g_item.saved_for_later,
                        ).first()
                        if existing:
                            existing.quantity = min(20, existing.quantity + g_item.quantity)
                            existing.save(update_fields=["quantity", "updated_at"])
                        else:
                            g_item.cart = cart
                            g_item.save(update_fields=["cart"])
                    if guest_cart.coupon_code and not cart.coupon_code:
                        cart.coupon_code = guest_cart.coupon_code
                        cart.save(update_fields=["coupon_code"])
                    guest_cart.delete()
        return cart

    session_key = request.headers.get("X-Cart-Session") or request.COOKIES.get("cart_session")
    if not session_key:
        if not request.session.session_key:
            request.session.create()
        session_key = request.session.session_key
    cart, _ = Cart.objects.get_or_create(session_key=session_key, user__isnull=True)
    return cart


class CartItemSerializer(serializers.ModelSerializer):
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_slug = serializers.CharField(source="product.slug", read_only=True)
    variant_name = serializers.CharField(source="variant.name", read_only=True)
    sku = serializers.CharField(source="variant.sku", read_only=True)
    color = serializers.CharField(source="variant.color", read_only=True)
    size = serializers.CharField(source="variant.size", read_only=True)
    unit_price = serializers.DecimalField(
        source="variant.price", max_digits=12, decimal_places=2, read_only=True
    )
    compare_at_price = serializers.DecimalField(
        source="variant.compare_at_price", max_digits=12, decimal_places=2, read_only=True
    )
    tax_rate = serializers.DecimalField(
        source="product.tax_rate", max_digits=5, decimal_places=2, read_only=True
    )
    image_url = serializers.SerializerMethodField()
    line_total = serializers.ReadOnlyField()
    max_quantity = serializers.SerializerMethodField()

    class Meta:
        model = CartItem
        fields = [
            "id",
            "product",
            "product_name",
            "product_slug",
            "variant",
            "variant_name",
            "sku",
            "color",
            "size",
            "unit_price",
            "compare_at_price",
            "tax_rate",
            "quantity",
            "saved_for_later",
            "image_url",
            "line_total",
            "max_quantity",
        ]

    def get_image_url(self, obj):
        if obj.variant.image_url:
            return obj.variant.image_url
        img = obj.product.images.first()
        return img.url if img else ""

    def get_max_quantity(self, obj):
        inv = getattr(obj.variant, "inventory", None)
        if not inv:
            return 0
        return 20 if inv.allow_backorder else min(20, inv.quantity_available)


def serialize_cart(cart: Cart, user=None, shipping_method="standard", payment_method="razorpay") -> dict:
    active_items = list(
        cart.items.filter(saved_for_later=False)
        .select_related("product", "variant", "variant__inventory")
        .prefetch_related("product__images")
    )
    saved_items = list(
        cart.items.filter(saved_for_later=True)
        .select_related("product", "variant", "variant__inventory")
        .prefetch_related("product__images")
    )
    pricing = calculate_cart_pricing(
        items=active_items,
        shipping_method=shipping_method,
        payment_method=payment_method,
        coupon_code=cart.coupon_code,
        user=user,
    )
    return {
        "id": str(cart.id),
        "session_key": cart.session_key,
        "total_items": sum(i.quantity for i in active_items),
        "items": CartItemSerializer(active_items, many=True).data,
        "saved_items": CartItemSerializer(saved_items, many=True).data,
        "coupon_code": pricing["coupon_code"],
        "coupon_message": pricing["coupon_message"],
        "subtotal": str(pricing["subtotal"]),
        "discount_amount": str(pricing["discount_amount"]),
        "tax_amount": str(pricing["tax_amount"]),
        "cgst_amount": str(pricing["cgst_amount"]),
        "sgst_amount": str(pricing["sgst_amount"]),
        "shipping_fee": str(pricing["shipping_fee"]),
        "free_shipping_threshold": str(pricing["free_shipping_threshold"]),
        "free_shipping_remaining": str(pricing["free_shipping_remaining"]),
        "cod_fee": str(pricing["cod_fee"]),
        "total_amount": str(pricing["total_amount"]),
    }


class CartView(APIView):
    permission_classes = [permissions.AllowAny]

    def get(self, request):
        cart = get_or_create_cart(request)
        shipping_method = request.query_params.get("shipping_method", "standard")
        payment_method = request.query_params.get("payment_method", "razorpay")
        return Response(serialize_cart(cart, request.user, shipping_method, payment_method))


class CartAddItemView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        variant_id = request.data.get("variant_id")
        try:
            quantity = int(request.data.get("quantity", 1))
        except (TypeError, ValueError):
            return Response({"detail": "Invalid quantity."}, status=status.HTTP_400_BAD_REQUEST)
        if quantity < 1 or quantity > 20:
            return Response({"detail": "Quantity must be between 1 and 20."}, status=status.HTTP_400_BAD_REQUEST)

        variant = (
            ProductVariant.objects.select_related("product", "inventory")
            .filter(id=variant_id, is_active=True, product__is_active=True)
            .first()
        )
        if not variant:
            return Response({"detail": "Product variant not found."}, status=status.HTTP_404_NOT_FOUND)

        inv = getattr(variant, "inventory", None)
        available = inv.quantity_available if inv else 0
        cart = get_or_create_cart(request)

        item = CartItem.objects.filter(cart=cart, variant=variant, saved_for_later=False).first()
        new_qty = (item.quantity + quantity) if item else quantity
        if (not inv or not inv.allow_backorder) and new_qty > available:
            return Response(
                {"detail": f"Only {available} unit(s) currently available in stock."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if item:
            item.quantity = min(20, new_qty)
            item.save(update_fields=["quantity", "updated_at"])
        else:
            CartItem.objects.create(
                cart=cart,
                product=variant.product,
                variant=variant,
                quantity=quantity,
                saved_for_later=False,
            )
        return Response(serialize_cart(cart, request.user), status=status.HTTP_200_OK)


class CartItemDetailView(APIView):
    permission_classes = [permissions.AllowAny]

    def patch(self, request, item_id):
        cart = get_or_create_cart(request)
        item = CartItem.objects.select_related("variant", "variant__inventory").filter(
            id=item_id, cart=cart
        ).first()
        if not item:
            return Response({"detail": "Cart item not found."}, status=status.HTTP_404_NOT_FOUND)

        if "saved_for_later" in request.data:
            target_saved = bool(request.data["saved_for_later"])
            existing = CartItem.objects.filter(
                cart=cart, variant=item.variant, saved_for_later=target_saved
            ).exclude(pk=item.pk).first()
            if existing:
                existing.quantity = min(20, existing.quantity + item.quantity)
                existing.save(update_fields=["quantity", "updated_at"])
                item.delete()
            else:
                item.saved_for_later = target_saved
                item.save(update_fields=["saved_for_later", "updated_at"])
            return Response(serialize_cart(cart, request.user))

        if "quantity" in request.data:
            try:
                qty = int(request.data["quantity"])
            except (TypeError, ValueError):
                return Response({"detail": "Invalid quantity."}, status=status.HTTP_400_BAD_REQUEST)
            if qty <= 0:
                item.delete()
                return Response(serialize_cart(cart, request.user))
            inv = getattr(item.variant, "inventory", None)
            if (not inv or not inv.allow_backorder) and qty > (inv.quantity_available if inv else 0):
                return Response(
                    {"detail": f"Only {inv.quantity_available if inv else 0} unit(s) available."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            item.quantity = min(20, qty)
            item.save(update_fields=["quantity", "updated_at"])

        return Response(serialize_cart(cart, request.user))

    def delete(self, request, item_id):
        cart = get_or_create_cart(request)
        CartItem.objects.filter(id=item_id, cart=cart).delete()
        return Response(serialize_cart(cart, request.user))


class CartCouponView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        cart = get_or_create_cart(request)
        code = (request.data.get("code") or "").strip().upper()
        if not code:
            cart.coupon_code = ""
            cart.save(update_fields=["coupon_code", "updated_at"])
            return Response(serialize_cart(cart, request.user))

        active_items = list(cart.items.filter(saved_for_later=False).select_related("product", "variant"))
        pricing = calculate_cart_pricing(items=active_items, coupon_code=code, user=request.user)
        if not pricing["coupon"]:
            return Response(
                {"detail": pricing["coupon_message"] or "Invalid coupon code."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        cart.coupon_code = pricing["coupon"].code
        cart.save(update_fields=["coupon_code", "updated_at"])
        return Response(serialize_cart(cart, request.user))

    def delete(self, request):
        cart = get_or_create_cart(request)
        cart.coupon_code = ""
        cart.save(update_fields=["coupon_code", "updated_at"])
        return Response(serialize_cart(cart, request.user))


class WishlistItemSerializer(serializers.ModelSerializer):
    product = ProductListSerializer(read_only=True)

    class Meta:
        model = WishlistItem
        fields = ["id", "product", "variant", "created_at"]


class WishlistViewSet(viewsets.ModelViewSet):
    serializer_class = WishlistItemSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        return (
            WishlistItem.objects.filter(user=self.request.user)
            .select_related("product", "product__category")
            .prefetch_related("product__images", "product__variants", "product__variants__inventory")
        )

    def create(self, request, *args, **kwargs):
        product_id = request.data.get("product_id")
        product = Product.objects.filter(id=product_id, is_active=True).first()
        if not product:
            return Response({"detail": "Product not found."}, status=status.HTTP_404_NOT_FOUND)
        item, created = WishlistItem.objects.get_or_create(
            user=request.user,
            product=product,
            defaults={"variant_id": request.data.get("variant_id")},
        )
        return Response(
            WishlistItemSerializer(item).data,
            status=status.HTTP_201_CREATED if created else status.HTTP_200_OK,
        )


class RecentlyViewedView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        items = (
            RecentlyViewed.objects.filter(user=request.user)
            .select_related("product", "product__category")
            .prefetch_related("product__images", "product__variants", "product__variants__inventory")[:8]
        )
        return Response(ProductListSerializer([i.product for i in items], many=True).data)

    def post(self, request):
        product_id = request.data.get("product_id")
        product = Product.objects.filter(id=product_id, is_active=True).first()
        if product:
            RecentlyViewed.objects.update_or_create(
                user=request.user, product=product, defaults={}
            )
        return Response({"ok": True})

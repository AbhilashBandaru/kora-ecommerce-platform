from django.conf import settings
from rest_framework import serializers
from apps.inventory.models import Inventory
from .models import Category, Product, ProductImage, ProductVariant, Review


class CategorySerializer(serializers.ModelSerializer):
    product_count = serializers.IntegerField(read_only=True, default=0)
    subcategories = serializers.SerializerMethodField()

    class Meta:
        model = Category
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "image_url",
            "parent",
            "sort_order",
            "is_active",
            "is_featured",
            "product_count",
            "subcategories",
        ]

    def get_subcategories(self, obj):
        if hasattr(obj, "prefetched_subs"):
            subs = obj.prefetched_subs
        else:
            subs = obj.subcategories.filter(is_active=True)
        return [
            {"id": str(s.id), "name": s.name, "slug": s.slug, "image_url": s.image_url}
            for s in subs
        ]


class ProductImageSerializer(serializers.ModelSerializer):
    url = serializers.ReadOnlyField()

    class Meta:
        model = ProductImage
        fields = ["id", "url", "image_url", "image_file", "alt_text", "is_primary", "sort_order", "variant"]
        extra_kwargs = {"image_file": {"write_only": True, "required": False}}

    def validate_image_file(self, value):
        if not value:
            return value
        max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
        if value.size > max_bytes:
            raise serializers.ValidationError(f"Image size must be under {settings.MAX_UPLOAD_SIZE_MB} MB.")
        if value.content_type not in settings.ALLOWED_IMAGE_CONTENT_TYPES:
            raise serializers.ValidationError("Only JPEG, PNG, and WebP images are allowed.")
        return value


class ProductVariantSerializer(serializers.ModelSerializer):
    quantity_available = serializers.SerializerMethodField()
    quantity_on_hand = serializers.SerializerMethodField()
    is_in_stock = serializers.SerializerMethodField()
    is_low_stock = serializers.SerializerMethodField()

    class Meta:
        model = ProductVariant
        fields = [
            "id",
            "sku",
            "name",
            "color",
            "color_hex",
            "size",
            "material",
            "attributes",
            "price",
            "compare_at_price",
            "weight_grams",
            "image_url",
            "is_default",
            "is_active",
            "quantity_available",
            "quantity_on_hand",
            "is_in_stock",
            "is_low_stock",
        ]

    def _get_inv(self, obj):
        return getattr(obj, "inventory", None)

    def get_quantity_available(self, obj):
        inv = self._get_inv(obj)
        return inv.quantity_available if inv else 0

    def get_quantity_on_hand(self, obj):
        inv = self._get_inv(obj)
        return inv.quantity_on_hand if inv else 0

    def get_is_in_stock(self, obj):
        inv = self._get_inv(obj)
        return inv.is_in_stock if inv else False

    def get_is_low_stock(self, obj):
        inv = self._get_inv(obj)
        return inv.is_low_stock if inv else False


class ReviewSerializer(serializers.ModelSerializer):
    user_name = serializers.SerializerMethodField()
    product_name = serializers.CharField(source="product.name", read_only=True)
    product_slug = serializers.CharField(source="product.slug", read_only=True)

    class Meta:
        model = Review
        fields = [
            "id",
            "product",
            "product_name",
            "product_slug",
            "user_name",
            "rating",
            "title",
            "comment",
            "is_verified_purchase",
            "status",
            "helpful_count",
            "created_at",
        ]
        read_only_fields = [
            "id",
            "product",
            "product_name",
            "product_slug",
            "user_name",
            "is_verified_purchase",
            "status",
            "helpful_count",
            "created_at",
        ]

    def get_user_name(self, obj):
        return obj.user.full_name or obj.user.email.split("@")[0]


class ProductListSerializer(serializers.ModelSerializer):
    category_name = serializers.CharField(source="category.name", read_only=True)
    category_slug = serializers.CharField(source="category.slug", read_only=True)
    primary_image = serializers.SerializerMethodField()
    discount_percentage = serializers.ReadOnlyField()
    in_stock = serializers.SerializerMethodField()
    default_variant_id = serializers.SerializerMethodField()
    color_swatches = serializers.SerializerMethodField()

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "slug",
            "sku_prefix",
            "brand",
            "category",
            "category_name",
            "category_slug",
            "short_description",
            "base_price",
            "compare_at_price",
            "discount_percentage",
            "tax_rate",
            "is_featured",
            "is_new_arrival",
            "is_bestseller",
            "is_active",
            "average_rating",
            "review_count",
            "primary_image",
            "in_stock",
            "default_variant_id",
            "color_swatches",
        ]

    def get_primary_image(self, obj):
        imgs = list(obj.images.all())
        if imgs:
            return imgs[0].url
        variants = list(obj.variants.all())
        for v in variants:
            if v.image_url:
                return v.image_url
        return ""

    def get_in_stock(self, obj):
        for v in obj.variants.all():
            if not v.is_active:
                continue
            inv = getattr(v, "inventory", None)
            if inv and inv.is_in_stock:
                return True
        return False

    def get_default_variant_id(self, obj):
        variants = [v for v in obj.variants.all() if v.is_active]
        default = next((v for v in variants if v.is_default), variants[0] if variants else None)
        return str(default.id) if default else None

    def get_color_swatches(self, obj):
        seen = set()
        swatches = []
        for v in obj.variants.all():
            if v.is_active and v.color_hex and v.color_hex not in seen:
                seen.add(v.color_hex)
                swatches.append({"color": v.color, "hex": v.color_hex, "variant_id": str(v.id)})
        return swatches[:5]


class ProductDetailSerializer(ProductListSerializer):
    images = ProductImageSerializer(many=True, read_only=True)
    variants = ProductVariantSerializer(many=True, read_only=True)
    reviews = serializers.SerializerMethodField()

    class Meta(ProductListSerializer.Meta):
        fields = ProductListSerializer.Meta.fields + [
            "description",
            "highlights",
            "specifications",
            "hsn_code",
            "tags",
            "meta_title",
            "meta_description",
            "images",
            "variants",
            "reviews",
            "created_at",
            "updated_at",
        ]

    def get_reviews(self, obj):
        qs = obj.reviews.filter(status=Review.Status.APPROVED).select_related("user")[:20]
        return ReviewSerializer(qs, many=True).data


class AdminProductWriteSerializer(serializers.ModelSerializer):
    initial_stock = serializers.IntegerField(write_only=True, required=False, default=25, min_value=0)
    primary_image_url = serializers.URLField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = Product
        fields = [
            "id",
            "name",
            "slug",
            "sku_prefix",
            "brand",
            "category",
            "short_description",
            "description",
            "highlights",
            "specifications",
            "base_price",
            "compare_at_price",
            "tax_rate",
            "hsn_code",
            "tags",
            "is_active",
            "is_featured",
            "is_new_arrival",
            "is_bestseller",
            "meta_title",
            "meta_description",
            "initial_stock",
            "primary_image_url",
        ]

    def create(self, validated_data):
        initial_stock = validated_data.pop("initial_stock", 25)
        primary_image_url = validated_data.pop("primary_image_url", "")
        product = super().create(validated_data)
        if primary_image_url:
            ProductImage.objects.create(
                product=product,
                image_url=primary_image_url,
                alt_text=product.name,
                is_primary=True,
                sort_order=0,
            )
        variant = ProductVariant.objects.create(
            product=product,
            sku=f"{product.sku_prefix}-STD",
            name="Standard Edition",
            price=product.base_price,
            compare_at_price=product.compare_at_price,
            image_url=primary_image_url,
            is_default=True,
        )
        Inventory.objects.create(variant=variant, quantity_on_hand=initial_stock)
        return product

    def update(self, instance, validated_data):
        validated_data.pop("initial_stock", None)
        primary_image_url = validated_data.pop("primary_image_url", None)
        product = super().update(instance, validated_data)
        if primary_image_url:
            img = product.images.filter(is_primary=True).first()
            if img:
                img.image_url = primary_image_url
                img.save(update_fields=["image_url"])
            else:
                ProductImage.objects.create(
                    product=product,
                    image_url=primary_image_url,
                    alt_text=product.name,
                    is_primary=True,
                    sort_order=0,
                )
        return product

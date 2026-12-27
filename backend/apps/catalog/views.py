from django.db.models import Count, Prefetch, Q
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.response import Response
from apps.accounts.permissions import IsAdminOrReadOnly, IsAdminRole
from apps.audit.services import log_audit_event
from apps.orders.models import Order, OrderItem
from .filters import ProductFilter
from .models import Category, Product, ProductVariant, Review
from .serializers import (
    AdminProductWriteSerializer,
    CategorySerializer,
    ProductDetailSerializer,
    ProductImageSerializer,
    ProductListSerializer,
    ProductVariantSerializer,
    ReviewSerializer,
)


class CategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [IsAdminOrReadOnly]
    lookup_field = "slug"
    pagination_class = None

    def get_queryset(self):
        qs = (
            Category.objects.annotate(
                product_count=Count("products", filter=Q(products__is_active=True))
            )
            .prefetch_related(
                Prefetch(
                    "subcategories",
                    queryset=Category.objects.filter(is_active=True),
                    to_attr="prefetched_subs",
                )
            )
            .order_by("sort_order", "name")
        )
        if not (self.request.user.is_authenticated and self.request.user.is_admin_role):
            qs = qs.filter(is_active=True)
        if self.request.query_params.get("top_level") == "true":
            qs = qs.filter(parent__isnull=True)
        return qs


class ProductViewSet(viewsets.ReadOnlyModelViewSet):
    lookup_field = "slug"
    permission_classes = [permissions.AllowAny]
    filterset_class = ProductFilter
    search_fields = ["name", "brand", "short_description", "description", "sku_prefix", "category__name"]
    ordering_fields = ["base_price", "created_at", "average_rating", "review_count", "name"]
    ordering = ["-is_featured", "-created_at"]

    def get_queryset(self):
        return (
            Product.objects.filter(is_active=True)
            .select_related("category")
            .prefetch_related("images", "variants", "variants__inventory")
        )

    def get_serializer_class(self):
        if self.action == "retrieve":
            return ProductDetailSerializer
        return ProductListSerializer

    @action(detail=True, methods=["get"])
    def related(self, request, slug=None):
        product = self.get_object()
        qs = (
            self.get_queryset()
            .filter(category=product.category)
            .exclude(pk=product.pk)[:4]
        )
        if qs.count() < 4:
            extra = (
                self.get_queryset()
                .exclude(pk__in=[product.pk, *[p.pk for p in qs]])[: 4 - qs.count()]
            )
            items = list(qs) + list(extra)
        else:
            items = list(qs)
        return Response(ProductListSerializer(items, many=True).data)

    @action(detail=True, methods=["get", "post"], permission_classes=[permissions.IsAuthenticatedOrReadOnly])
    def reviews(self, request, slug=None):
        product = self.get_object()
        if request.method == "GET":
            qs = product.reviews.filter(status=Review.Status.APPROVED).select_related("user")
            return Response(ReviewSerializer(qs, many=True).data)

        if Review.objects.filter(product=product, user=request.user).exists():
            return Response(
                {"detail": "You have already reviewed this product."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        serializer = ReviewSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        verified = OrderItem.objects.filter(
            order__user=request.user,
            product=product,
            order__status__in=[Order.Status.DELIVERED, Order.Status.CONFIRMED, Order.Status.SHIPPED],
        ).exists()
        review = serializer.save(
            product=product,
            user=request.user,
            is_verified_purchase=verified,
            status=Review.Status.APPROVED,
        )
        product.refresh_rating_stats()
        return Response(ReviewSerializer(review).data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=["get"])
    def compare(self, request):
        raw_slugs = request.query_params.get("slugs", "")
        slugs = [s.strip() for s in raw_slugs.split(",") if s.strip()][:4]
        qs = self.get_queryset().filter(slug__in=slugs)
        return Response(ProductDetailSerializer(qs, many=True).data)


class AdminProductViewSet(viewsets.ModelViewSet):
    permission_classes = [IsAdminRole]
    parser_classes = [JSONParser, MultiPartParser, FormParser]
    search_fields = ["name", "sku_prefix", "brand", "category__name"]
    filterset_fields = ["is_active", "is_featured", "category"]
    ordering_fields = ["created_at", "base_price", "name"]

    def get_queryset(self):
        return (
            Product.objects.all()
            .select_related("category")
            .prefetch_related("images", "variants", "variants__inventory")
            .order_by("-created_at")
        )

    def get_serializer_class(self):
        if self.action in {"create", "update", "partial_update"}:
            return AdminProductWriteSerializer
        if self.action == "retrieve":
            return ProductDetailSerializer
        return ProductListSerializer

    def perform_create(self, serializer):
        product = serializer.save()
        log_audit_event(
            action="admin.product_created",
            resource_type="product",
            resource_id=str(product.id),
            description=f"Created product {product.name}",
            actor=self.request.user,
            request=self.request,
        )

    def perform_update(self, serializer):
        product = serializer.save()
        log_audit_event(
            action="admin.product_updated",
            resource_type="product",
            resource_id=str(product.id),
            description=f"Updated product {product.name}",
            actor=self.request.user,
            request=self.request,
        )

    @action(detail=True, methods=["post"])
    def upload_image(self, request, pk=None):
        product = self.get_object()
        serializer = ProductImageSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        img = serializer.save(product=product)
        return Response(ProductImageSerializer(img).data, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    def variants(self, request, pk=None):
        product = self.get_object()
        serializer = ProductVariantSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        variant = ProductVariant.objects.create(product=product, **serializer.validated_data)
        from apps.inventory.models import Inventory

        qty = int(request.data.get("quantity_on_hand", 10))
        Inventory.objects.get_or_create(variant=variant, defaults={"quantity_on_hand": max(0, qty)})
        return Response(ProductVariantSerializer(variant).data, status=status.HTTP_201_CREATED)


class AdminCategoryViewSet(viewsets.ModelViewSet):
    serializer_class = CategorySerializer
    permission_classes = [IsAdminRole]
    pagination_class = None
    queryset = Category.objects.all().order_by("sort_order", "name")


class AdminReviewViewSet(viewsets.ModelViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [IsAdminRole]
    http_method_names = ["get", "patch", "delete", "head", "options"]
    filterset_fields = ["status", "rating"]
    search_fields = ["title", "comment", "product__name", "user__email"]
    queryset = Review.objects.select_related("product", "user").order_by("-created_at")

    def partial_update(self, request, *args, **kwargs):
        review = self.get_object()
        new_status = request.data.get("status")
        if new_status in dict(Review.Status.choices):
            review.status = new_status
            review.save(update_fields=["status", "updated_at"])
            review.product.refresh_rating_stats()
            log_audit_event(
                action="admin.review_moderated",
                resource_type="review",
                resource_id=str(review.id),
                description=f"Review marked {new_status}",
                actor=request.user,
                request=request,
            )
        return Response(ReviewSerializer(review).data)

    def perform_destroy(self, instance):
        product = instance.product
        instance.delete()
        product.refresh_rating_stats()


class MyReviewsViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = ReviewSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        return Review.objects.filter(user=self.request.user).select_related("product", "user")

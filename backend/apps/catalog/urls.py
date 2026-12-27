from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    AdminCategoryViewSet,
    AdminProductViewSet,
    AdminReviewViewSet,
    CategoryViewSet,
    MyReviewsViewSet,
    ProductViewSet,
)

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="categories")
router.register("products", ProductViewSet, basename="products")
router.register("my-reviews", MyReviewsViewSet, basename="my-reviews")

admin_router = DefaultRouter()
admin_router.register("products", AdminProductViewSet, basename="admin-products")
admin_router.register("categories", AdminCategoryViewSet, basename="admin-categories")
admin_router.register("reviews", AdminReviewViewSet, basename="admin-reviews")

urlpatterns = [
    path("", include(router.urls)),
    path("admin/", include(admin_router.urls)),
]

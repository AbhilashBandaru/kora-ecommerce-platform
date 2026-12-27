from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    CartAddItemView,
    CartCouponView,
    CartItemDetailView,
    CartView,
    RecentlyViewedView,
    WishlistViewSet,
)

router = DefaultRouter()
router.register("wishlist", WishlistViewSet, basename="wishlist")

urlpatterns = [
    path("cart/", CartView.as_view(), name="cart-detail"),
    path("cart/items/", CartAddItemView.as_view(), name="cart-add-item"),
    path("cart/items/<uuid:item_id>/", CartItemDetailView.as_view(), name="cart-item-detail"),
    path("cart/coupon/", CartCouponView.as_view(), name="cart-coupon"),
    path("recently-viewed/", RecentlyViewedView.as_view(), name="recently-viewed"),
    path("", include(router.urls)),
]

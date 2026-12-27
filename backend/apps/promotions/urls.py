from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    AdminCouponViewSet,
    AdminStoreConfigView,
    PublicCouponListView,
    PublicStoreConfigView,
)

router = DefaultRouter()
router.register("coupons", AdminCouponViewSet, basename="admin-coupons")

urlpatterns = [
    path("store/config/", PublicStoreConfigView.as_view(), name="store-config"),
    path("coupons/active/", PublicCouponListView.as_view(), name="coupons-active"),
    path("admin/store-config/", AdminStoreConfigView.as_view(), name="admin-store-config"),
    path("admin/", include(router.urls)),
]

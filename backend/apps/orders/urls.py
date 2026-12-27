from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import AdminOrderViewSet, AdminReturnRequestViewSet, OrderViewSet

router = DefaultRouter()
router.register("orders", OrderViewSet, basename="orders")

admin_router = DefaultRouter()
admin_router.register("orders", AdminOrderViewSet, basename="admin-orders")
admin_router.register("returns", AdminReturnRequestViewSet, basename="admin-returns")

urlpatterns = [
    path("", include(router.urls)),
    path("admin/", include(admin_router.urls)),
]

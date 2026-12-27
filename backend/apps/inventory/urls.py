from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import AdminInventoryViewSet

router = DefaultRouter()
router.register("inventory", AdminInventoryViewSet, basename="admin-inventory")

urlpatterns = [
    path("admin/", include(router.urls)),
]

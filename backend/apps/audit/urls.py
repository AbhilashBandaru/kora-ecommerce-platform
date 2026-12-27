from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import AdminAuditLogViewSet

router = DefaultRouter()
router.register("audit-logs", AdminAuditLogViewSet, basename="admin-audit-logs")

urlpatterns = [path("admin/", include(router.urls))]

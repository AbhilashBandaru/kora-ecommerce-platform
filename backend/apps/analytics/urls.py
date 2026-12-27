from django.urls import path
from .views import (
    AdminDashboardOverviewView,
    AdminExportCustomersCSVView,
    AdminExportInventoryCSVView,
    AdminExportOrdersCSVView,
)

urlpatterns = [
    path("admin/analytics/overview/", AdminDashboardOverviewView.as_view(), name="admin-analytics-overview"),
    path("admin/analytics/export/orders/", AdminExportOrdersCSVView.as_view(), name="admin-export-orders"),
    path("admin/analytics/export/inventory/", AdminExportInventoryCSVView.as_view(), name="admin-export-inventory"),
    path("admin/analytics/export/customers/", AdminExportCustomersCSVView.as_view(), name="admin-export-customers"),
]

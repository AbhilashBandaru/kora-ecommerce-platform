from django.urls import path
from .views import AdminDashboardOverviewView

urlpatterns = [
    path("admin/analytics/overview/", AdminDashboardOverviewView.as_view(), name="admin-analytics-overview"),
]

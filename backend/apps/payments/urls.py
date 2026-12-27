from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    AdminPaymentViewSet,
    CreateRazorpayOrderView,
    RazorpayWebhookView,
    SimulateTestPaymentView,
    VerifyRazorpayPaymentView,
)

admin_router = DefaultRouter()
admin_router.register("payments", AdminPaymentViewSet, basename="admin-payments")

urlpatterns = [
    path("payments/razorpay/create-order/", CreateRazorpayOrderView.as_view(), name="rzp-create-order"),
    path("payments/razorpay/verify/", VerifyRazorpayPaymentView.as_view(), name="rzp-verify"),
    path("payments/razorpay/simulate-test/", SimulateTestPaymentView.as_view(), name="rzp-simulate-test"),
    path("payments/razorpay/webhook/", RazorpayWebhookView.as_view(), name="rzp-webhook"),
    path("admin/", include(admin_router.urls)),
]

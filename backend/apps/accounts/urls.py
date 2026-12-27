from django.urls import include, path
from rest_framework.routers import DefaultRouter
from .views import (
    AddressViewSet,
    AdminCustomerViewSet,
    ChangePasswordView,
    CsrfCookieView,
    ForgotPasswordView,
    LoginView,
    LogoutView,
    MeView,
    MfaChallengeView,
    MfaDisableView,
    MfaSetupView,
    MfaVerifySetupView,
    RefreshTokenView,
    RegisterView,
    ResetPasswordView,
    RevokeAllOtherSessionsView,
    RevokeSessionView,
    UserSessionListView,
    VerifyEmailView,
)

router = DefaultRouter()
router.register("addresses", AddressViewSet, basename="addresses")

admin_router = DefaultRouter()
admin_router.register("customers", AdminCustomerViewSet, basename="admin-customers")

urlpatterns = [
    path("auth/csrf/", CsrfCookieView.as_view(), name="auth-csrf"),
    path("auth/register/", RegisterView.as_view(), name="auth-register"),
    path("auth/login/", LoginView.as_view(), name="auth-login"),
    path("auth/logout/", LogoutView.as_view(), name="auth-logout"),
    path("auth/refresh/", RefreshTokenView.as_view(), name="auth-refresh"),
    path("auth/me/", MeView.as_view(), name="auth-me"),
    path("auth/change-password/", ChangePasswordView.as_view(), name="auth-change-password"),
    path("auth/forgot-password/", ForgotPasswordView.as_view(), name="auth-forgot-password"),
    path("auth/reset-password/", ResetPasswordView.as_view(), name="auth-reset-password"),
    path("auth/verify-email/", VerifyEmailView.as_view(), name="auth-verify-email"),
    path("auth/mfa/setup/", MfaSetupView.as_view(), name="auth-mfa-setup"),
    path("auth/mfa/verify-setup/", MfaVerifySetupView.as_view(), name="auth-mfa-verify-setup"),
    path("auth/mfa/challenge/", MfaChallengeView.as_view(), name="auth-mfa-challenge"),
    path("auth/mfa/disable/", MfaDisableView.as_view(), name="auth-mfa-disable"),
    path("auth/sessions/", UserSessionListView.as_view(), name="auth-sessions"),
    path("auth/sessions/revoke-all/", RevokeAllOtherSessionsView.as_view(), name="auth-sessions-revoke-all"),
    path("auth/sessions/<uuid:session_id>/revoke/", RevokeSessionView.as_view(), name="auth-session-revoke"),
    path("", include(router.urls)),
    path("admin/", include(admin_router.urls)),
]

import hashlib
import secrets
from datetime import timedelta
from django.conf import settings
from django.contrib.auth.hashers import check_password
from django.db.models import Count, DecimalField, Sum, Value
from django.db.models.functions import Coalesce
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import permissions, status, viewsets
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from apps.audit.services import get_client_ip, log_audit_event
from apps.notifications.models import Notification
from apps.notifications.services import notify_user
from .models import Address, CustomerProfile, OneTimeToken, PasswordHistory, User, UserSession
from .permissions import IsAdminRole, IsStrictAdmin
from .security import (
    build_otpauth_uri,
    generate_backup_codes,
    generate_totp_secret,
    hash_backup_code,
    summarize_user_agent,
    verify_totp_code,
)
from .serializers import (
    AddressSerializer,
    AdminCustomerSerializer,
    ChangePasswordSerializer,
    ForgotPasswordSerializer,
    LoginSerializer,
    ProfileUpdateSerializer,
    RegisterSerializer,
    ResetPasswordSerializer,
    UserSerializer,
    UserSessionSerializer,
)

MAX_FAILED_LOGINS = 5
LOCKOUT_MINUTES = 15
PASSWORD_HISTORY_LIMIT = 3


def _password_was_recently_used(user: User, candidate_password: str) -> bool:
    if user.check_password(candidate_password):
        return True
    recent = user.password_history.order_by("-created_at")[:PASSWORD_HISTORY_LIMIT]
    return any(check_password(candidate_password, entry.password_hash) for entry in recent)


def _record_password_history(user: User) -> None:
    PasswordHistory.objects.create(user=user, password_hash=user.password)
    keep_ids = list(
        user.password_history.order_by("-created_at").values_list("id", flat=True)[:PASSWORD_HISTORY_LIMIT]
    )
    user.password_history.exclude(id__in=keep_ids).delete()


def _verify_mfa_code_or_backup(user: User, code: str) -> tuple[bool, bool]:
    """Verify TOTP code or single-use backup code. Returns (valid, used_backup_code)."""
    if not code:
        return False, False
    if user.mfa_secret and verify_totp_code(user.mfa_secret, code):
        return True, False
    candidate_hash = hash_backup_code(code)
    stored = list(user.mfa_backup_codes or [])
    if candidate_hash in stored:
        stored.remove(candidate_hash)
        user.mfa_backup_codes = stored
        user.save(update_fields=["mfa_backup_codes"])
        return True, True
    return False, False


def _hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _issue_one_time_token(user: User, purpose: str, hours: int = 24) -> str:
    raw = secrets.token_urlsafe(32)
    OneTimeToken.objects.create(
        user=user,
        purpose=purpose,
        token_hash=_hash_token(raw),
        expires_at=timezone.now() + timedelta(hours=hours),
    )
    return raw


def _set_auth_cookies(response: Response, access: str, refresh: str) -> None:
    cookie_kwargs = {
        "httponly": True,
        "secure": settings.COOKIE_SECURE,
        "samesite": settings.COOKIE_SAMESITE,
        "path": "/",
    }
    response.set_cookie(
        "access_token",
        access,
        max_age=int(settings.SIMPLE_JWT["ACCESS_TOKEN_LIFETIME"].total_seconds()),
        **cookie_kwargs,
    )
    response.set_cookie(
        "refresh_token",
        refresh,
        max_age=int(settings.SIMPLE_JWT["REFRESH_TOKEN_LIFETIME"].total_seconds()),
        **cookie_kwargs,
    )


def _clear_auth_cookies(response: Response) -> None:
    response.delete_cookie("access_token", path="/")
    response.delete_cookie("refresh_token", path="/")


def _token_payload(user: User, request=None) -> tuple[dict, str, str]:
    refresh = RefreshToken.for_user(user)
    access = str(refresh.access_token)
    refresh_str = str(refresh)
    jti = str(refresh.payload.get("jti", ""))
    if jti:
        ua = request.META.get("HTTP_USER_AGENT", "")[:300] if request else ""
        UserSession.objects.create(
            user=user,
            refresh_jti=jti,
            device_label=summarize_user_agent(ua),
            ip_address=get_client_ip(request),
            user_agent=ua,
        )
    return (
        {
            "user": UserSerializer(user).data,
            "access": access,
            "refresh": refresh_str,
        },
        access,
        refresh_str,
    )


class CsrfCookieView(APIView):
    """Issue a CSRF cookie for SPA cookie-authenticated requests."""

    permission_classes = [permissions.AllowAny]

    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response({"detail": "CSRF cookie set."})


class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        raw_token = _issue_one_time_token(user, OneTimeToken.Purpose.EMAIL_VERIFY, hours=48)
        verify_url = f"{settings.FRONTEND_URL}/verify-email?token={raw_token}"
        notify_user(
            user=user,
            title="Welcome to KORA — Verify your email",
            message=f"Hi {user.first_name}, welcome to KORA! Verify your email here: {verify_url}",
            category=Notification.Category.ACCOUNT,
            link="/account/profile",
            send_email=True,
        )
        log_audit_event(
            action="auth.register",
            resource_type="user",
            resource_id=str(user.id),
            description=f"New customer registered: {user.email}",
            actor=user,
            request=request,
        )
        payload, access, refresh = _token_payload(user, request=request)
        response = Response(payload, status=status.HTTP_201_CREATED)
        _set_auth_cookies(response, access, refresh)
        return response


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        password = serializer.validated_data["password"]

        user = User.objects.filter(email=email).first()
        if not user:
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        if user.is_locked():
            return Response(
                {"detail": "Account temporarily locked due to repeated failed attempts. Try again later."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        if not user.is_active:
            return Response(
                {"detail": "This account has been deactivated."},
                status=status.HTTP_403_FORBIDDEN,
            )
        if not user.check_password(password):
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= MAX_FAILED_LOGINS:
                user.locked_until = timezone.now() + timedelta(minutes=LOCKOUT_MINUTES)
            user.save(update_fields=["failed_login_attempts", "locked_until"])
            return Response(
                {"detail": "Invalid email or password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        user.failed_login_attempts = 0
        user.locked_until = None
        user.last_login = timezone.now()
        user.save(update_fields=["failed_login_attempts", "locked_until", "last_login"])

        # Enforce second factor (TOTP MFA) before issuing JWT cookies
        if user.mfa_enabled and user.mfa_secret:
            challenge_token = _issue_one_time_token(
                user, OneTimeToken.Purpose.MFA_CHALLENGE, hours=1
            )
            log_audit_event(
                action="auth.mfa_challenge_issued",
                resource_type="user",
                resource_id=str(user.id),
                description=f"MFA challenge required for {user.email}",
                actor=user,
                request=request,
            )
            return Response(
                {
                    "mfa_required": True,
                    "mfa_token": challenge_token,
                    "detail": "Enter the 6-digit code from your authenticator app or a recovery code.",
                },
                status=status.HTTP_200_OK,
            )

        log_audit_event(
            action="auth.login",
            resource_type="user",
            resource_id=str(user.id),
            description=f"Login: {user.email}",
            actor=user,
            request=request,
        )
        payload, access, refresh = _token_payload(user, request=request)
        response = Response(payload, status=status.HTTP_200_OK)
        _set_auth_cookies(response, access, refresh)
        return response


class LogoutView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        raw_refresh = request.data.get("refresh") or request.COOKIES.get("refresh_token")
        if raw_refresh:
            try:
                token = RefreshToken(raw_refresh)
                jti = str(token.payload.get("jti", ""))
                if jti:
                    UserSession.objects.filter(refresh_jti=jti).update(is_revoked=True)
                token.blacklist()
            except TokenError:
                pass
        response = Response({"detail": "Signed out successfully."})
        _clear_auth_cookies(response)
        return response


class RefreshTokenView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        raw_refresh = request.data.get("refresh") or request.COOKIES.get("refresh_token")
        if not raw_refresh:
            return Response({"detail": "Refresh token missing."}, status=status.HTTP_401_UNAUTHORIZED)
        try:
            old_refresh = RefreshToken(raw_refresh)
            jti = str(old_refresh.payload.get("jti", ""))
            session = UserSession.objects.filter(refresh_jti=jti).first() if jti else None
            if session and session.is_revoked:
                response = Response(
                    {"detail": "This session has been revoked."},
                    status=status.HTTP_401_UNAUTHORIZED,
                )
                _clear_auth_cookies(response)
                return response

            user_id = old_refresh.payload.get("user_id")
            user = User.objects.filter(id=user_id, is_active=True).first()
            if not user:
                return Response({"detail": "User not found."}, status=status.HTTP_401_UNAUTHORIZED)
            if session:
                session.is_revoked = True
                session.save(update_fields=["is_revoked", "last_used_at"])
            old_refresh.blacklist()
            payload, access, new_refresh = _token_payload(user, request=request)
            response = Response(payload, status=status.HTTP_200_OK)
            _set_auth_cookies(response, access, new_refresh)
            return response
        except TokenError:
            response = Response({"detail": "Invalid or expired token."}, status=status.HTTP_401_UNAUTHORIZED)
            _clear_auth_cookies(response)
            return response


class MeView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        CustomerProfile.objects.get_or_create(user=request.user)
        return Response(UserSerializer(request.user).data)

    def patch(self, request):
        serializer = ProfileUpdateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        user = request.user
        for field in ("first_name", "last_name", "phone"):
            if field in data:
                setattr(user, field, data[field])
        user.save()

        profile, _ = CustomerProfile.objects.get_or_create(user=user)
        for field in ("date_of_birth", "marketing_opt_in", "gstin"):
            if field in data:
                setattr(profile, field, data[field])
        profile.save()
        return Response(UserSerializer(user).data)


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        serializer = ChangePasswordSerializer(data=request.data, context={"user": request.user})
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["current_password"]):
            return Response(
                {"detail": "Current password is incorrect."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        new_pw = serializer.validated_data["new_password"]
        if _password_was_recently_used(request.user, new_pw):
            return Response(
                {"detail": f"Cannot reuse any of your last {PASSWORD_HISTORY_LIMIT} passwords."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        _record_password_history(request.user)
        request.user.set_password(new_pw)
        request.user.save(update_fields=["password", "updated_at"])
        log_audit_event(
            action="auth.password_changed",
            resource_type="user",
            resource_id=str(request.user.id),
            description="User changed password",
            actor=request.user,
            request=request,
        )
        return Response({"detail": "Password updated successfully."})


class ForgotPasswordView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = ForgotPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        user = User.objects.filter(email=email, is_active=True).first()
        if user:
            raw_token = _issue_one_time_token(user, OneTimeToken.Purpose.PASSWORD_RESET, hours=1)
            reset_url = f"{settings.FRONTEND_URL}/reset-password?token={raw_token}"
            notify_user(
                user=user,
                title="Reset your KORA password",
                message=f"Use this link within 1 hour to reset your password: {reset_url}",
                category=Notification.Category.ACCOUNT,
                send_email=True,
            )
        # Always return generic message to avoid user enumeration
        return Response(
            {"detail": "If an account exists for that email, a password reset link has been sent."}
        )


class ResetPasswordView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = ResetPasswordSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_hash = _hash_token(serializer.validated_data["token"])
        token = (
            OneTimeToken.objects.select_related("user")
            .filter(token_hash=token_hash, purpose=OneTimeToken.Purpose.PASSWORD_RESET)
            .first()
        )
        if not token or not token.is_valid:
            return Response(
                {"detail": "Invalid or expired password reset token."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user = token.user
        new_pw = serializer.validated_data["new_password"]
        if _password_was_recently_used(user, new_pw):
            return Response(
                {"detail": f"Cannot reuse any of your last {PASSWORD_HISTORY_LIMIT} passwords."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        _record_password_history(user)
        user.set_password(new_pw)
        user.failed_login_attempts = 0
        user.locked_until = None
        user.save(update_fields=["password", "failed_login_attempts", "locked_until", "updated_at"])
        token.used_at = timezone.now()
        token.save(update_fields=["used_at"])
        # Revoke all active sessions on password reset
        UserSession.objects.filter(user=user, is_revoked=False).update(is_revoked=True)
        return Response({"detail": "Password reset successfully. You can now sign in."})


class VerifyEmailView(APIView):
    permission_classes = [permissions.AllowAny]

    def post(self, request):
        raw_token = request.data.get("token", "")
        if not raw_token:
            return Response({"detail": "Verification token required."}, status=status.HTTP_400_BAD_REQUEST)
        token = (
            OneTimeToken.objects.select_related("user")
            .filter(token_hash=_hash_token(raw_token), purpose=OneTimeToken.Purpose.EMAIL_VERIFY)
            .first()
        )
        if not token or not token.is_valid:
            return Response({"detail": "Invalid or expired verification token."}, status=status.HTTP_400_BAD_REQUEST)
        user = token.user
        user.email_verified = True
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified", "email_verified_at"])
        token.used_at = timezone.now()
        token.save(update_fields=["used_at"])
        return Response({"detail": "Email verified successfully."})


class AddressViewSet(viewsets.ModelViewSet):
    serializer_class = AddressSerializer
    permission_classes = [permissions.IsAuthenticated]
    pagination_class = None

    def get_queryset(self):
        return Address.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        is_first = not Address.objects.filter(user=self.request.user).exists()
        serializer.save(
            user=self.request.user,
            is_default_shipping=serializer.validated_data.get("is_default_shipping", is_first),
            is_default_billing=serializer.validated_data.get("is_default_billing", is_first),
        )


class AdminCustomerViewSet(viewsets.ModelViewSet):
    serializer_class = AdminCustomerSerializer
    permission_classes = [IsAdminRole]
    http_method_names = ["get", "patch", "head", "options"]
    search_fields = ["email", "first_name", "last_name", "phone"]
    filterset_fields = ["role", "is_active", "email_verified"]
    ordering_fields = ["created_at", "orders_count", "total_spent"]

    def get_queryset(self):
        return User.objects.annotate(
            orders_count=Count("orders"),
            total_spent=Coalesce(
                Sum("orders__total_amount"),
                Value(0),
                output_field=DecimalField(max_digits=12, decimal_places=2),
            ),
        ).order_by("-created_at")

    def get_permissions(self):
        if self.action in {"partial_update", "update"}:
            return [IsStrictAdmin()]
        return [IsAdminRole()]

    def perform_update(self, serializer):
        instance = serializer.save()
        log_audit_event(
            action="admin.user_updated",
            resource_type="user",
            resource_id=str(instance.id),
            description=f"Updated user {instance.email}",
            changes=serializer.validated_data,
            actor=self.request.user,
            request=self.request,
        )


# ---- v2: MFA (TOTP + Single-use Backup Codes) ----

class MfaSetupView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        if user.mfa_enabled:
            return Response(
                {"detail": "MFA is already enabled on this account."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        secret = generate_totp_secret()
        plain_codes, hashed_codes = generate_backup_codes(8)
        user.mfa_secret = secret
        user.mfa_backup_codes = hashed_codes
        user.save(update_fields=["mfa_secret", "mfa_backup_codes"])
        return Response(
            {
                "secret": secret,
                "otpauth_uri": build_otpauth_uri(secret, user.email),
                "backup_codes": plain_codes,
                "detail": "Save these backup codes safely. Enter a 6-digit code from your authenticator app to confirm setup.",
            }
        )


class MfaVerifySetupView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        user = request.user
        code = str(request.data.get("code", "")).strip()
        if not user.mfa_secret:
            return Response(
                {"detail": "Start MFA setup first."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if not verify_totp_code(user.mfa_secret, code):
            return Response(
                {"detail": "Invalid 6-digit verification code."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        user.mfa_enabled = True
        user.save(update_fields=["mfa_enabled"])
        log_audit_event(
            action="auth.mfa_enabled",
            resource_type="user",
            resource_id=str(user.id),
            description=f"MFA enabled for {user.email}",
            actor=user,
            request=request,
        )
        return Response({"detail": "Two-factor authentication is now enabled.", "mfa_enabled": True})


class MfaChallengeView(APIView):
    permission_classes = [permissions.AllowAny]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "auth"

    def post(self, request):
        raw_token = str(request.data.get("mfa_token", "")).strip()
        code = str(request.data.get("code", "")).strip()
        if not raw_token or not code:
            return Response(
                {"detail": "MFA token and verification code are required."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        token = (
            OneTimeToken.objects.select_related("user")
            .filter(token_hash=_hash_token(raw_token), purpose=OneTimeToken.Purpose.MFA_CHALLENGE)
            .first()
        )
        if not token or not token.is_valid:
            return Response(
                {"detail": "Invalid or expired MFA challenge. Please sign in again."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        user = token.user
        valid, used_backup = _verify_mfa_code_or_backup(user, code)
        if not valid:
            log_audit_event(
                action="auth.mfa_failed",
                resource_type="user",
                resource_id=str(user.id),
                description=f"Failed MFA attempt for {user.email}",
                actor=user,
                request=request,
            )
            return Response(
                {"detail": "Invalid verification or recovery code."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
        token.used_at = timezone.now()
        token.save(update_fields=["used_at"])
        log_audit_event(
            action="auth.mfa_login_success",
            resource_type="user",
            resource_id=str(user.id),
            description=f"MFA login succeeded ({'backup_code' if used_backup else 'totp'})",
            actor=user,
            request=request,
        )
        payload, access, refresh = _token_payload(user, request=request)
        payload["used_backup_code"] = used_backup
        response = Response(payload, status=status.HTTP_200_OK)
        _set_auth_cookies(response, access, refresh)
        return response


class MfaDisableView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        user = request.user
        password = str(request.data.get("password", ""))
        code = str(request.data.get("code", "")).strip()
        if not user.check_password(password):
            return Response({"detail": "Incorrect password."}, status=status.HTTP_400_BAD_REQUEST)
        valid, _ = _verify_mfa_code_or_backup(user, code)
        if user.mfa_enabled and not valid:
            return Response({"detail": "Invalid verification code."}, status=status.HTTP_400_BAD_REQUEST)
        user.mfa_enabled = False
        user.mfa_secret = ""
        user.mfa_backup_codes = []
        user.save(update_fields=["mfa_enabled", "mfa_secret", "mfa_backup_codes"])
        log_audit_event(
            action="auth.mfa_disabled",
            resource_type="user",
            resource_id=str(user.id),
            description=f"MFA disabled for {user.email}",
            actor=user,
            request=request,
        )
        return Response({"detail": "Two-factor authentication disabled.", "mfa_enabled": False})


# ---- v2: Active Session / Device Management ----

class UserSessionListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        raw_refresh = request.COOKIES.get("refresh_token")
        current_jti = None
        if raw_refresh:
            try:
                current_jti = str(RefreshToken(raw_refresh).payload.get("jti", ""))
            except TokenError:
                current_jti = None
        sessions = UserSession.objects.filter(user=request.user, is_revoked=False)[:20]
        return Response(
            UserSessionSerializer(sessions, many=True, context={"current_jti": current_jti}).data
        )


class RevokeSessionView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request, session_id):
        session = UserSession.objects.filter(id=session_id, user=request.user).first()
        if not session:
            return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
        session.is_revoked = True
        session.save(update_fields=["is_revoked", "last_used_at"])
        log_audit_event(
            action="auth.session_revoked",
            resource_type="user_session",
            resource_id=str(session.id),
            description=f"Revoked session {session.device_label}",
            actor=request.user,
            request=request,
        )
        return Response({"detail": "Session revoked."})


class RevokeAllOtherSessionsView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        raw_refresh = request.COOKIES.get("refresh_token")
        current_jti = None
        if raw_refresh:
            try:
                current_jti = str(RefreshToken(raw_refresh).payload.get("jti", ""))
            except TokenError:
                current_jti = None
        qs = UserSession.objects.filter(user=request.user, is_revoked=False)
        if current_jti:
            qs = qs.exclude(refresh_jti=current_jti)
        count = qs.update(is_revoked=True)
        log_audit_event(
            action="auth.sessions_revoked_all",
            resource_type="user",
            resource_id=str(request.user.id),
            description=f"Revoked {count} other session(s)",
            actor=request.user,
            request=request,
        )
        return Response({"detail": f"Signed out {count} other device(s).", "revoked_count": count})

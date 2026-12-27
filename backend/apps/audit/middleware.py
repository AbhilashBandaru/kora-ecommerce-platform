import logging
import time

logger = logging.getLogger(__name__)

CSP_POLICY = (
    "default-src 'self'; "
    "script-src 'self' https://checkout.razorpay.com; "
    "frame-src 'self' https://api.razorpay.com https://checkout.razorpay.com; "
    "img-src 'self' data: https:; "
    "style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "connect-src 'self' https://api.razorpay.com https://lumberjack.razorpay.com; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "frame-ancestors 'none';"
)


class RequestAuditMiddleware:
    """Attach security headers (CSP, Permissions-Policy, COOP) and log 5xx API requests."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.monotonic()
        response = self.get_response(request)
        duration_ms = round((time.monotonic() - start) * 1000, 1)

        response["X-Content-Type-Options"] = "nosniff"
        response["X-Frame-Options"] = "DENY"
        response["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response["Permissions-Policy"] = "camera=(), microphone=(), geolocation=()"
        response["Cross-Origin-Opener-Policy"] = "same-origin-allow-popups"
        if not request.path.startswith("/api/v1/docs") and not request.path.startswith("/django-admin"):
            response["Content-Security-Policy"] = CSP_POLICY

        if request.path.startswith("/api/"):
            response["X-Response-Time-Ms"] = str(duration_ms)
            if response.status_code >= 500:
                logger.error(
                    "%s %s -> %s (%sms)",
                    request.method,
                    request.path,
                    response.status_code,
                    duration_ms,
                )
        return response

import logging
import time

logger = logging.getLogger(__name__)


class RequestAuditMiddleware:
    """Attach security headers and log slow/mutating API requests."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        start = time.monotonic()
        response = self.get_response(request)
        duration_ms = round((time.monotonic() - start) * 1000, 1)

        response["X-Content-Type-Options"] = "nosniff"
        response["X-Frame-Options"] = "DENY"
        response["Referrer-Policy"] = "strict-origin-when-cross-origin"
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

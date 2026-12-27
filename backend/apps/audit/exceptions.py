import logging
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler

logger = logging.getLogger(__name__)


def safe_exception_handler(exc, context):
    """Return consistent, non-leaking JSON errors."""
    response = exception_handler(exc, context)
    if response is not None:
        detail = response.data
        message = "Request could not be completed."
        if isinstance(detail, dict):
            if "detail" in detail:
                message = str(detail["detail"])
            else:
                first_key = next(iter(detail), None)
                if first_key:
                    val = detail[first_key]
                    message = f"{first_key}: {val[0] if isinstance(val, list) else val}"
        elif isinstance(detail, list) and detail:
            message = str(detail[0])

        response.data = {
            "error": True,
            "status_code": response.status_code,
            "message": message,
            "details": detail,
        }
        return response

    view = context.get("view")
    logger.exception("Unhandled exception in %s: %s", view.__class__.__name__ if view else "view", exc)
    return Response(
        {
            "error": True,
            "status_code": status.HTTP_500_INTERNAL_SERVER_ERROR,
            "message": "An unexpected server error occurred. Please try again later.",
        },
        status=status.HTTP_500_INTERNAL_SERVER_ERROR,
    )

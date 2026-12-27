import logging
from .models import AuditLog

logger = logging.getLogger(__name__)


def get_client_ip(request) -> str | None:
    if request is None:
        return None
    xff = request.META.get("HTTP_X_FORWARDED_FOR")
    if xff:
        return xff.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR")


def log_audit_event(
    *,
    action: str,
    resource_type: str,
    resource_id: str = "",
    description: str = "",
    changes: dict | None = None,
    actor=None,
    request=None,
) -> AuditLog | None:
    try:
        user = actor or (
            request.user
            if request is not None and getattr(request, "user", None) and request.user.is_authenticated
            else None
        )
        return AuditLog.objects.create(
            actor=user,
            actor_email=getattr(user, "email", "") if user else "",
            action=action,
            resource_type=resource_type,
            resource_id=str(resource_id),
            description=description[:255],
            changes=changes or {},
            ip_address=get_client_ip(request),
            user_agent=(request.META.get("HTTP_USER_AGENT", "")[:300] if request else ""),
        )
    except Exception as exc:
        logger.warning("Failed to record audit log: %s", exc)
        return None

import logging
from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone
from .models import Notification

logger = logging.getLogger(__name__)


def notify_user(
    *,
    user,
    title: str,
    message: str,
    category: str = Notification.Category.ORDER,
    link: str = "",
    send_email: bool = False,
) -> Notification:
    notification = Notification.objects.create(
        user=user,
        channel=Notification.Channel.EMAIL if send_email else Notification.Channel.IN_APP,
        category=category,
        title=title,
        message=message,
        link=link,
        sent_at=timezone.now(),
    )
    if send_email and getattr(user, "email", None):
        try:
            send_mail(
                subject=f"[KORA] {title}",
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
        except Exception as exc:
            logger.warning("Email send failed for %s: %s", user.email, exc)
    return notification

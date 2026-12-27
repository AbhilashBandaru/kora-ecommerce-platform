import os
from django.core.exceptions import ImproperlyConfigured
from .base import *  # noqa: F401,F403

DEBUG = False

if not os.getenv("DJANGO_SECRET_KEY") or SECRET_KEY.startswith("insecure-"):  # noqa: F405
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be set to a strong secret in production.")

if os.getenv("RAZORPAY_MODE", "test").lower() == "live" and not env_bool("ALLOW_LIVE_PAYMENTS", False):  # noqa: F405
    raise ImproperlyConfigured("Live payments are blocked unless ALLOW_LIVE_PAYMENTS=True is explicitly approved.")

SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)  # noqa: F405
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
COOKIE_SECURE = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

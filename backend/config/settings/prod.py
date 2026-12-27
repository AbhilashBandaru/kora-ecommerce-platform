import os
from django.core.exceptions import ImproperlyConfigured
from .base import *  # noqa: F401,F403

DEBUG = False

if not os.getenv("DJANGO_SECRET_KEY") or SECRET_KEY.startswith("insecure-"):  # noqa: F405
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be set to a strong secret in production.")

if len(SECRET_KEY) < 32:  # noqa: F405
    raise ImproperlyConfigured("DJANGO_SECRET_KEY must be at least 32 characters long.")

if USE_SQLITE_FALLBACK:  # noqa: F405
    raise ImproperlyConfigured("USE_SQLITE_FALLBACK must be False in production.")

if os.getenv("RAZORPAY_MODE", "test").lower() == "live" and not env_bool("ALLOW_LIVE_PAYMENTS", False):  # noqa: F405
    raise ImproperlyConfigured("Live payments are blocked unless ALLOW_LIVE_PAYMENTS=True is explicitly approved.")

# Disable demo payment simulator by default in staging/production
ENABLE_DEMO_PAYMENT_SIMULATOR = env_bool("ENABLE_DEMO_PAYMENT_SIMULATOR", False)  # noqa: F405

SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)  # noqa: F405
SECURE_HSTS_SECONDS = 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_HSTS_PRELOAD = True
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
COOKIE_SECURE = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

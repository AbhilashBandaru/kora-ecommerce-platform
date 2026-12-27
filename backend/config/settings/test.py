from .base import *  # noqa: F401,F403

DEBUG = False
SECRET_KEY = "test-secret-key-not-for-production-use-only-for-pytest-runs-123456"
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.MD5PasswordHasher",
]
EMAIL_BACKEND = "django.core.mail.backends.locmem.EmailBackend"
RAZORPAY_MODE = "test"
RAZORPAY_KEY_ID = "rzp_test_unit_test_key"
RAZORPAY_KEY_SECRET = "unit_test_razorpay_secret_key"
RAZORPAY_WEBHOOK_SECRET = "unit_test_webhook_secret_key"
ENABLE_DEMO_PAYMENT_SIMULATOR = True
COOKIE_SECURE = False
SESSION_COOKIE_SECURE = False
CSRF_COOKIE_SECURE = False
REST_FRAMEWORK["DEFAULT_THROTTLE_CLASSES"] = []  # noqa: F405
REST_FRAMEWORK["DEFAULT_THROTTLE_RATES"] = {  # noqa: F405
    "anon": "10000/minute",
    "user": "10000/minute",
    "auth": "10000/minute",
    "password_reset": "10000/minute",
    "payment": "10000/minute",
    "webhook": "10000/minute",
}

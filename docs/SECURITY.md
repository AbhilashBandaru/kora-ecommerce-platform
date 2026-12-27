# Security Architecture & OWASP Controls

| Area | Implemented Control |
| --- | --- |
| **SQL Injection** | Parameterized Django ORM queries only; zero raw SQL string interpolation. |
| **XSS** | React auto-escaping, safe JSON API responses, `X-Content-Type-Options: nosniff`. |
| **CSRF & Cookies** | `HttpOnly` auth cookies, `SameSite=Lax`, explicit `CORS_ALLOWED_ORIGINS` & `CSRF_TRUSTED_ORIGINS`, `COOKIE_SECURE=True` in prod. |
| **Auth & Brute Force** | Strong Django password hashers/validators, JWT rotation + blacklist, 5-attempt account lockout (15 min), DRF scoped rate throttling. |
| **Broken Access Control & IDOR** | All customer querysets scoped to `request.user`; admin routes strictly enforce `IsAdminRole` on backend. |
| **Mass Assignment** | Explicit serializer `fields` and `read_only_fields`; users cannot self-assign `role` or `is_staff`. |
| **Payment Tampering** | Server-side order totals, HMAC-SHA256 signature verification (`hmac.compare_digest`), webhook signature verification, unique `event_id` idempotency. |
| **Sensitive Data** | Zero storage of card numbers/CVVs; secrets loaded from environment variables; safe error handler hides stack traces. |
| **File Uploads** | Strict MIME allowlist (`jpeg`, `png`, `webp`) and 5 MB max size validation. |
| **Audit Trail** | `AuditLog` records registrations, logins, password changes, order lifecycle, payments, refunds, and admin actions. |

## Verification Run
- `bandit -q -r backend/apps -x backend/apps/*/migrations -ll` executed with **0 medium/high findings**.
- Production settings (`config.settings.prod`) block startup if `DJANGO_SECRET_KEY` is missing/insecure or if `RAZORPAY_MODE=live` without explicit `ALLOW_LIVE_PAYMENTS=True`.

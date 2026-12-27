# Deployment & Pre-Production Guide

## 1. Pre-Production Checklist (Staging)
- [ ] Run automated readiness suite: `.\scripts\preprod_check.ps1`
- [ ] Copy `.env.staging.example` to `.env` on the server and populate strong random secrets:
  - `DJANGO_SETTINGS_MODULE=config.settings.prod`
  - `DJANGO_DEBUG=False`
  - `DJANGO_SECRET_KEY` (64+ random characters)
  - `USE_SQLITE_FALLBACK=False` (PostgreSQL 16 required)
  - `COOKIE_SECURE=True` & `SECURE_SSL_REDIRECT=True`
  - `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `FRONTEND_URL` set to exact HTTPS staging domain
- [ ] Keep **Razorpay in test mode** for staging:
  - `RAZORPAY_MODE=test`
  - `ALLOW_LIVE_PAYMENTS=False`
  - `ENABLE_DEMO_PAYMENT_SIMULATOR=False`
  - Configure real `rzp_test_*` keys + webhook URL `https://<domain>/api/v1/payments/razorpay/webhook/`
- [ ] Configure real SMTP email provider (`EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend`).
- [ ] Replace placeholder legal policies (`/privacy-policy`, `/terms`, `/return-policy`) with counsel-reviewed text.
- [ ] Do **NOT** run `seed_store` in production. Create your real admin account via `createsuperuser`.

## 2. Build & Launch Staging/Production Stack
```bash
docker compose -f docker-compose.prod.yml up -d --build
```
*(Runs PostgreSQL 16, Django on Gunicorn with healthcheck, built React SPA, and Nginx reverse proxy — auto-runs `migrate --noinput` and `collectstatic --noinput`.)*

Create the initial administrator account:
```bash
docker compose -f docker-compose.prod.yml exec backend python manage.py createsuperuser
```

Schedule expired stock reservation cleanup (cron every 15 min):
```cron
*/15 * * * * docker compose -f /path/to/app/docker-compose.prod.yml exec -T backend python manage.py release_expired_reservations
```

## 3. Database Backup & Restore
```bash
# Backup
docker compose -f docker-compose.prod.yml exec -T db pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" > backup_$(date +%Y%m%d_%H%M%S).sql

# Restore (ONLY with explicit approval)
cat backup.sql | docker compose -f docker-compose.prod.yml exec -T db psql -U "$POSTGRES_USER" "$POSTGRES_DB"
```

## 4. Smoke Verification After Deploy
1. `GET https://<domain>/api/v1/health/` → `{"status": "ok", "database": "connected"}`
2. Storefront loads over HTTPS with CSP, HSTS, `X-Frame-Options: DENY`, and `nosniff` headers.
3. Admin login + enable **TOTP 2FA** immediately on all admin accounts.
4. Place a test order with `rzp_test_*` credentials, verify signature capture, invoice PDF download, and webhook idempotency.

## 5. Rollback
```bash
git checkout <previous-known-good-tag>
docker compose -f docker-compose.prod.yml up -d --build
```

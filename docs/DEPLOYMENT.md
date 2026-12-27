# Deployment Guide

## Production Checklist
1. Copy `.env.example` to `.env` and populate strong random secrets:
   - `DJANGO_SETTINGS_MODULE=config.settings.prod`
   - `DJANGO_DEBUG=False`
   - `DJANGO_SECRET_KEY=<50+ char random string>`
   - `COOKIE_SECURE=True`
   - `ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS` set to your real HTTPS domain
2. Configure managed **PostgreSQL 16** and regular automated backups.
3. Run migrations and collect static files:
   ```bash
   python manage.py migrate
   python manage.py collectstatic --noinput
   ```
4. Launch Docker Compose production profile with Nginx:
   ```bash
   docker compose --profile production up -d --build
   ```
5. Terminate TLS/HTTPS via reverse proxy (e.g., Let's Encrypt / Cloudflare / ALB).
6. Keep `RAZORPAY_MODE=test` until full staging validation and explicit business approval for live credentials.

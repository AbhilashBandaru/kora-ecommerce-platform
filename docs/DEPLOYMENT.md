# How to Deploy KORA

This guide covers three ways to deploy **KORA** safely in staging or production.

> **Security Rule:** Never commit `.env` files, real API keys, or database passwords to Git. Keep `RAZORPAY_MODE=test` and `ALLOW_LIVE_PAYMENTS=False` until explicit business approval after full staging verification.

---

## Option 1: Docker Compose on Any VPS (DigitalOcean, AWS EC2, Hetzner, Linode)

Best for full control with PostgreSQL 16, Gunicorn, React SPA, and Nginx reverse proxy in one command.

1. Clone the repository on your server:
   ```bash
   git clone https://github.com/AbhilashBandaru/kora-ecommerce-platform.git
   cd kora-ecommerce-platform
   ```
2. Create your server `.env` from [.env.staging.example](../.env.staging.example):
   ```bash
   cp .env.staging.example .env
   nano .env
   ```
   Fill in:
   - `DJANGO_SECRET_KEY` (64+ random characters)
   - `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`
   - `DJANGO_ALLOWED_HOSTS`, `CORS_ALLOWED_ORIGINS`, `CSRF_TRUSTED_ORIGINS`, `FRONTEND_URL` (your HTTPS domain)
   - SMTP email settings
   - Razorpay test keys (`rzp_test_*`) while keeping `RAZORPAY_MODE=test`, `ALLOW_LIVE_PAYMENTS=False`, `ENABLE_DEMO_PAYMENT_SIMULATOR=False`
3. Build and start the production stack:
   ```bash
   docker compose -f docker-compose.prod.yml up -d --build
   ```
   *(Automatically applies migrations, runs `collectstatic`, launches Gunicorn with healthchecks, and starts Nginx on port `80`.)*
4. Put TLS/HTTPS in front of Nginx using Caddy, Certbot (Let's Encrypt), or a cloud load balancer.
5. Create your real administrator account (**do NOT run `seed_store` in production**):
   ```bash
   docker compose -f docker-compose.prod.yml exec backend python manage.py createsuperuser
   ```
6. Schedule expired stock-reservation cleanup every 15 minutes via cron:
   ```cron
   */15 * * * * docker compose -f /path/to/kora-ecommerce-platform/docker-compose.prod.yml exec -T backend python manage.py release_expired_reservations
   ```

---

## Option 2: Render (Backend + PostgreSQL) + Vercel (Frontend)

Uses the included [render.yaml](../render.yaml) and [frontend/vercel.json](../frontend/vercel.json) blueprints.

### Backend + PostgreSQL on Render
1. Go to [dashboard.render.com](https://dashboard.render.com) → **New + → Blueprint**.
2. Connect this GitHub repository → Render reads `render.yaml` and creates both `kora-postgres` and `kora-ecommerce-backend`.
3. Copy your backend URL (e.g. `https://kora-ecommerce-backend.onrender.com`).
4. In Render → **Environment**, set:
   - `DJANGO_ALLOWED_HOSTS=kora-ecommerce-backend.onrender.com`
   - `CORS_ALLOWED_ORIGINS=https://<your-app>.vercel.app`
   - `CSRF_TRUSTED_ORIGINS=https://<your-app>.vercel.app`
   - `FRONTEND_URL=https://<your-app>.vercel.app`
5. Note: `render.yaml` sets `COOKIE_SECURE=True` and `COOKIE_SAMESITE=None` so cross-origin `HttpOnly` auth cookies work cleanly over HTTPS between Vercel and Render.

### Frontend on Vercel
1. Go to [vercel.com/new](https://vercel.com/new) → import this repository.
2. Set **Root Directory** to `frontend`.
3. Add Environment Variable:
   - `VITE_API_BASE_URL=https://kora-ecommerce-backend.onrender.com/api/v1`
4. Click **Deploy** → copy your live `https://<your-app>.vercel.app` URL back into Render's CORS/CSRF settings above.

---

## Option 3: Free / No-Card Alternative Stack

If you do not want to attach a payment card for demos or staging:
- **Database:** [Neon](https://neon.tech) or [Supabase](https://supabase.com) (free PostgreSQL 16 tier)
- **Backend:** [Koyeb](https://www.koyeb.com) or a manual free **Web Service** on Render using your external Neon `POSTGRES_*` values
- **Frontend:** [Vercel](https://vercel.com/new) or [Netlify](https://www.netlify.com) (`Root Directory: frontend`, `VITE_API_BASE_URL=<backend>/api/v1`)

---

## Pre-Production Verification Script (Windows)

Before any release, run:
```powershell
.\scripts\preprod_check.ps1
```
This runs `pytest`, `ruff`, `bandit`, migration drift check, `tsc --noEmit`, `vitest`, `vite build`, and `manage.py check --deploy`.

---

## Post-Deploy Smoke Test

1. `GET https://<backend>/api/v1/health/` → returns `{"status": "ok", "database": "connected"}`.
2. Storefront loads over HTTPS with `Content-Security-Policy`, `Strict-Transport-Security`, `X-Frame-Options: DENY`, and `X-Content-Type-Options: nosniff`.
3. Sign in as admin and enable **TOTP Two-Factor Authentication** (`/account/security`).
4. Complete a test-mode order, verify payment capture, download the GST PDF invoice, and confirm webhook idempotency.

---

## Database Backup, Restore & Rollback

```bash
# Backup PostgreSQL
docker compose -f docker-compose.prod.yml exec -T db pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" > backup_$(date +%Y%m%d_%H%M%S).sql

# Restore (ONLY with explicit approval)
cat backup.sql | docker compose -f docker-compose.prod.yml exec -T db psql -U "$POSTGRES_USER" "$POSTGRES_DB"

# Rollback to a previous release tag
git checkout <previous-known-good-tag>
docker compose -f docker-compose.prod.yml up -d --build
```

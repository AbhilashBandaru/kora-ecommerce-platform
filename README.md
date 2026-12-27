# KORA — Full-Stack E-Commerce Platform

A modern, modular-monolithic full-stack e-commerce platform built with **Django REST Framework**, **PostgreSQL**, **React + TypeScript + Vite + Tailwind CSS**, and **Razorpay (Test Mode)**.

> **Demo Disclaimer:** Razorpay is configured in **test mode only** with placeholder credentials. Legal pages (`/privacy-policy`, `/terms`, `/return-policy`) are templates and are not reviewed legal advice.

## Key Features

### Customer Storefront
- Editorial, responsive shopping experience (desktop, tablet, mobile)
- Product catalogue with categories, subcategories, variants, color swatches, SKU & stock badges
- Search, multi-facet filters (category, price range, minimum rating, in-stock), sorting & pagination
- Product detail pages with gallery, specs, HSN/GST details, verified reviews & ratings
- Related products, side-by-side product comparison (`/compare`), and recently viewed products
- Persistent shopping bag (guest + authenticated auto-merge), slide-over cart drawer, free-shipping progress bar, Save for Later, and Wishlist
- Checkout with saved addresses, shipping options (Standard/Express), coupon validation, CGST/SGST breakdown, Razorpay test-mode payment verification, and Cash on Delivery (COD)

### Customer Account Portal (`/account`)
- Profile & optional B2B GSTIN management, password change
- Full address book management
- Order history, detailed tracking timeline, shipment carrier info
- Downloadable GST-ready PDF tax invoices (ReportLab)
- Self-service order cancellation (with automatic stock release/restock) and 14-day return requests
- My Reviews & Wishlist

### Admin Operations Console (`/admin`)
- Protected by server-side RBAC (`IsAdminRole`)
- Revenue & category analytics charts (Recharts), KPI overview, low-stock alerts
- Full CRUD for products, variants, coupons, and categories
- Inventory adjustments with immutable transaction ledger
- Order fulfillment status transitions & shipment tracking updates
- Customer directory, return request approvals, review moderation
- Payments ledger with test-mode refund processing
- Security & operational audit log viewer

## Tech Stack
- **Frontend:** React 19, TypeScript, Vite, Tailwind CSS, Framer Motion, React Router, TanStack Query, React Hook Form, Zod, Recharts, Lucide Icons, Sonner
- **Backend:** Python 3.12, Django 5.2, Django REST Framework, SimpleJWT (HttpOnly cookie + Bearer), django-filter, drf-spectacular (OpenAPI/Swagger), ReportLab, Razorpay SDK
- **Database:** PostgreSQL 16 (via Docker Compose) with optional SQLite fallback for isolated local dev
- **Testing & Quality:** Pytest, pytest-django, Vitest, Playwright E2E, Ruff, Bandit

## Architecture Overview

```mermaid
flowchart LR
    Browser["Customer / Admin Browser"] --> Nginx["Nginx / Vite"]
    Nginx --> Frontend["React 19 + TS + Vite"]
    Nginx -->|"/api/v1/*"| Backend["Django 5.2 + DRF"]
    Backend --> DB[("PostgreSQL 16")]
    Backend --> Razorpay["Razorpay (Test Mode)"]
```

See full system, checkout/payment sequence, and MFA/session diagrams in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Project Structure
```
ecommerce-platform/
├── backend/              # Django modular monolith (accounts, catalog, inventory, cart, promotions, orders, payments, notifications, audit, analytics)
├── frontend/             # React + TypeScript + Vite SPA
├── docker/nginx/         # Production reverse proxy config
├── docs/                 # Architecture, DB, API, Security, Payment, Testing, Deployment docs
├── scripts/              # Local setup scripts (PowerShell & Bash)
├── docker-compose.yml    # PostgreSQL + Backend + Frontend (+ production nginx profile)
├── .env.example          # Environment variable template (NEVER commit real .env)
└── README.md
```

## Quick Start (Docker Compose — Recommended)

```bash
cp .env.example .env
# Edit .env with strong local values (keep RAZORPAY_MODE=test)
docker compose up --build
```

Services:
- Storefront: `http://localhost:5173`
- Backend API: `http://localhost:8000/api/v1/`
- Interactive Swagger Docs: `http://localhost:8000/api/v1/docs/`
- Django Admin: `http://localhost:8000/django-admin/`

## Local Development (Without Docker)

### Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Use PostgreSQL by default, or set USE_SQLITE_FALLBACK=True for quick local dev
$env:USE_SQLITE_FALLBACK="True"
python manage.py migrate
python manage.py seed_store
python manage.py runserver
```

### Frontend
```powershell
cd frontend
npm install
npm run dev
```

## Demo Seed Accounts
| Role | Email | Password |
| --- | --- | --- |
| Admin | `admin@kora.example.com` | `Admin@12345` |
| Customer | `aarav@example.com` | `Customer@12345` |
| Customer | `priya@example.com` | `Customer@12345` |

Active seed coupons: `WELCOME10`, `SAVE500`, `STUDIO15`.

## Running Tests
```powershell
# Backend tests, lint, and security scan
backend\.venv\Scripts\pytest.exe -c backend\pytest.ini backend\tests
backend\.venv\Scripts\ruff.exe check backend\apps
backend\.venv\Scripts\bandit.exe -q -r backend\apps -x backend\apps\*\migrations -ll

# Frontend typecheck, unit tests, build, and E2E
npm --prefix frontend run typecheck
npm --prefix frontend test
npm --prefix frontend run build
npm --prefix frontend run test:e2e
```

## Documentation
- [Architecture](docs/ARCHITECTURE.md)
- [Database Design](docs/DATABASE_DESIGN.md)
- [API Documentation](docs/API_DOCUMENTATION.md)
- [Security](docs/SECURITY.md)
- [Payment Integration](docs/PAYMENT_INTEGRATION.md)
- [Testing](docs/TESTING.md)
- [Deployment](docs/DEPLOYMENT.md)

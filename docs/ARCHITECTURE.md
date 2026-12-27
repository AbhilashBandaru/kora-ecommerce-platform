# System Architecture

KORA uses a **modular monolithic architecture** separating frontend presentation from backend domain logic while avoiding unnecessary microservice complexity.

## 1. High-Level System Architecture

```mermaid
flowchart LR
    User["Customer / Admin Browser"] -->|"HTTPS / Cookies + CSRF"| Nginx["Nginx Reverse Proxy / Vite Dev"]
    Nginx -->|"SPA Static Assets"| Frontend["React 19 + TypeScript + Vite"]
    Nginx -->|"/api/v1/* REST JSON"| Backend["Django 5.2 + DRF (Gunicorn)"]

    subgraph BackendApps["Backend Domain Apps (Modular Monolith)"]
        Auth["accounts (JWT, TOTP 2FA, Sessions, RBAC)"]
        Catalog["catalog & inventory (Row-Locked Stock)"]
        Cart["cart & promotions (Coupons, GST Config)"]
        Orders["orders & invoices (PDF Tax Invoices)"]
        Payments["payments (Razorpay HMAC & Webhooks)"]
        Audit["audit, notifications & analytics (CSV)"]
    end

    Backend --> BackendApps
    BackendApps -->|"Django ORM + Atomic Locks"| DB[("PostgreSQL 16")]
    Payments -->|"Order Create / Refund (Test Mode)"| Razorpay["Razorpay API"]
    Razorpay -->|"Signed Webhook"| Payments
```

## 2. Checkout & Razorpay Payment Verification Flow

```mermaid
sequenceDiagram
    participant C as Customer (React)
    participant API as Django API
    participant DB as PostgreSQL
    participant RZP as Razorpay (Test Mode)

    C->>API: POST /api/v1/orders/checkout/
    API->>DB: BEGIN TRANSACTION + SELECT FOR UPDATE (inventory, coupon)
    API->>DB: Recalculate subtotal, discount, CGST/SGST, shipping
    API->>DB: Create Order + reserve stock (30 min TTL)
    API->>RZP: Create Razorpay Order (amount in paise)
    RZP-->>API: razorpay_order_id
    API-->>C: Order + razorpay_order_id
    C->>RZP: Customer completes Checkout.js payment
    RZP-->>C: payment_id + signature
    C->>API: POST /api/v1/payments/razorpay/verify/
    API->>API: Verify HMAC-SHA256 signature (fail closed)
    API->>DB: Capture Payment + commit reserved stock + issue invoice
    RZP->>API: POST /api/v1/payments/razorpay/webhook/
    API->>API: Verify X-Razorpay-Signature + deduplicate event_id
    API-->>C: Order Confirmed + GST PDF Invoice ready
```

## 3. Authentication, TOTP 2FA & Session Revocation Flow

```mermaid
sequenceDiagram
    participant U as User Browser
    participant API as Django Auth API
    participant DB as PostgreSQL

    U->>API: GET /api/v1/auth/csrf/
    API-->>U: Set csrftoken cookie
    U->>API: POST /api/v1/auth/login/ (email, password)
    API->>DB: Check lockout + verify hashed password
    alt MFA Enabled
        API-->>U: { mfa_required: true, mfa_token }
        U->>API: POST /api/v1/auth/mfa/challenge/ (mfa_token, TOTP/backup code)
        API->>DB: Verify RFC 6238 TOTP or consume single-use backup code
    end
    API->>DB: Record UserSession (device, IP, refresh_jti)
    API-->>U: Set HttpOnly access_token & refresh_token cookies
    U->>API: POST /api/v1/auth/sessions/{id}/revoke/
    API->>DB: Mark session revoked (blocks future token refresh)
```

## Domain App Responsibilities

- `accounts` — Custom email-based `User`, granular RBAC (`customer`, `staff`, `manager`, `admin`), profiles, addresses, HttpOnly JWT auth, TOTP 2FA + backup codes, `UserSession` tracking/revocation, `PasswordHistory`, and one-time tokens.
- `catalog` — Categories/subcategories, products, variants, images, reviews with moderation and rating aggregation.
- `inventory` — Per-variant stock (`on_hand`, `reserved`), row-locked reservations (`SELECT FOR UPDATE`), expired reservation cleanup command, and immutable transaction ledger.
- `cart` — Persistent guest/authenticated cart with automatic login merge, Save for Later, Wishlist, and Recently Viewed.
- `promotions` — Coupons with expiry, global/per-user usage limits, and singleton `StoreConfig` for GST and shipping thresholds.
- `orders` — Authoritative server-side pricing engine, immutable order item snapshots, status history, shipments, returns, auto-refund/coupon-restore on cancellation, and ReportLab PDF invoices.
- `payments` — Razorpay server-side order creation, fail-closed HMAC-SHA256 verification, webhook signature verification, idempotent `PaymentEvent` log, refunds, and gated test simulator (strictly separated from real verify).
- `notifications` — In-app & email notification service layer.
- `audit` — `AuditLog` persistence, safe non-leaking exception handler, and CSP / Permissions-Policy / COOP security-header middleware.
- `analytics` — Aggregated KPIs, 30-day revenue series, category breakdown, low-stock alerts, and formula-injection-safe CSV exports.

## Key Design Decisions

- **Server-side pricing authority:** Totals, discounts, CGST/SGST, and shipping fees are always recomputed on the server during checkout.
- **Anti-overselling:** Stock is reserved atomically using `transaction.atomic()` + `select_for_update()`.
- **Idempotent payments:** Payment capture and webhook events deduplicate against unique `event_id` and `Payment.status`.
- **Route-level code splitting:** React SPA lazy-loads secondary routes (including the Recharts Admin Dashboard), cutting the initial bundle size in half.

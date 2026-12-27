# System Architecture

KORA uses a **modular monolithic architecture** separating frontend presentation from backend domain logic while avoiding unnecessary microservice complexity.

## High-Level Flow
1. **React SPA (`frontend/`)** communicates over REST/JSON with `/api/v1/` using Axios with automatic JWT token refresh and HttpOnly cookie credentials.
2. **Django + DRF (`backend/`)** hosts independent domain apps:
   - `accounts` — Custom email-based `User`, roles (`customer`, `staff`, `manager`, `admin`), profiles, addresses, JWT auth, one-time tokens for email verification and password reset.
   - `catalog` — Categories/subcategories, products, variants, images, reviews with moderation and rating aggregation.
   - `inventory` — Per-variant stock (`on_hand`, `reserved`), row-locked reservations (`SELECT FOR UPDATE`), and immutable transaction ledger.
   - `cart` — Persistent guest/authenticated cart with automatic login merge, Save for Later, Wishlist, and Recently Viewed.
   - `promotions` — Coupons with expiry, global/per-user usage limits, and singleton `StoreConfig` for GST and shipping thresholds.
   - `orders` — Authoritative server-side pricing engine, immutable order item snapshots, status history, shipments, returns, and ReportLab PDF invoices.
   - `payments` — Razorpay server-side order creation, HMAC-SHA256 payment & webhook signature verification, idempotent `PaymentEvent` log, refunds, and gated test simulator.
   - `notifications` — In-app & email notification service layer.
   - `audit` — `AuditLog` persistence, safe non-leaking exception handler, and security-header middleware.
   - `analytics` — Aggregated KPIs, 30-day revenue series, category breakdown, and low-stock alerts.
3. **PostgreSQL 16** stores all relational state with foreign keys, check constraints, unique constraints, and B-tree indexes.

## Key Design Decisions
- **Server-side pricing authority:** Totals, discounts, CGST/SGST, and shipping fees are always recomputed on the server during checkout.
- **Anti-overselling:** Stock is reserved atomically using `transaction.atomic()` + `select_for_update()`.
- **Idempotent payments:** Payment capture and webhook events deduplicate against unique `event_id` and `Payment.status`.

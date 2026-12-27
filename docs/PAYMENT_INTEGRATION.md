# Razorpay Payment Integration (Test Mode)

## Safety Policy
- Only **test mode** (`RAZORPAY_MODE=test`) is enabled.
- Production settings refuse `RAZORPAY_MODE=live` unless `ALLOW_LIVE_PAYMENTS=True` is explicitly set after approval.
- Card numbers, CVVs, and banking credentials never touch KORA servers.

## End-to-End Flow
1. Customer submits checkout (`POST /api/v1/orders/checkout/`).
2. Backend validates stock with row locks, recomputes subtotal/coupon/CGST/SGST/shipping, creates `Order`, and creates a `Payment` record + Razorpay Order ID in paise.
3. **With real Razorpay test keys** (`rzp_test_...`): backend calls `razorpay.Client.order.create(...)`.
4. **With placeholder keys** (default dev): backend runs the gated `simulate-test` flow marked `is_simulated=True` so checkout works end-to-end without external credentials.
5. Verification (`POST /api/v1/payments/razorpay/verify/`): computes HMAC-SHA256 of `razorpay_order_id|razorpay_payment_id` with `RAZORPAY_KEY_SECRET` and compares via `hmac.compare_digest`.
6. Webhook (`POST /api/v1/payments/razorpay/webhook/`): verifies `X-Razorpay-Signature` against raw request body using `RAZORPAY_WEBHOOK_SECRET`, deduplicates by `PaymentEvent.event_id`, captures or marks payment failed idempotently.
7. Refunds (`POST /api/v1/admin/payments/{id}/refund/`): supports full and partial refunds and updates order/payment state + audit log.

## Configuring Real Razorpay Test Keys
1. Sign into Razorpay Dashboard → toggle **Test Mode**.
2. Create API Keys (`rzp_test_...`) and a Webhook pointing to `/api/v1/payments/razorpay/webhook/`.
3. Set `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, and `RAZORPAY_WEBHOOK_SECRET` in `.env`.

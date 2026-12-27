# Testing Guide

## Backend Tests (Pytest)
```powershell
backend\.venv\Scripts\pytest.exe -c backend\pytest.ini backend\tests
```
Covered scenarios:
- Registration, login, JWT issuance, mass-assignment role escalation blocking
- Brute-force lockout after 5 failed attempts
- User-enumeration protection on password reset
- RBAC enforcement on admin endpoints (401 anonymous / 403 customer / 200 admin)
- Product listing, category/price filtering, detail response
- Cart stock validation, coupon calculation, GST math
- Wishlist and verified review creation + rating refresh
- COD checkout, inventory deduction, PDF tax invoice generation, cancellation restock
- Razorpay signature verification (reject forged signature, accept valid HMAC, commit reserved stock)
- Webhook signature check, duplicate webhook idempotency, admin refund flow
- IDOR prevention (customer cannot view/cancel another customer's order)

## Frontend Tests
```powershell
npm --prefix frontend run typecheck
npm --prefix frontend test
npm --prefix frontend run build
```

## Playwright End-to-End Tests
With backend (`localhost:8000`) and frontend (`localhost:5173`) running:
```powershell
npx --prefix frontend playwright install chromium
npm --prefix frontend run test:e2e
```

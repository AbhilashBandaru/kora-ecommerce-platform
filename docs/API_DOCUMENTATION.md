# API Documentation

Interactive OpenAPI 3 documentation is served live by the backend:
- Schema JSON: `GET /api/v1/schema/`
- Swagger UI: `GET /api/v1/docs/`

## Endpoint Summary

### Health & Config
- `GET /api/v1/health/`
- `GET /api/v1/store/config/`
- `GET /api/v1/coupons/active/`

### Auth & Customer
- `POST /api/v1/auth/register/`
- `POST /api/v1/auth/login/`
- `POST /api/v1/auth/logout/`
- `POST /api/v1/auth/refresh/`
- `GET | PATCH /api/v1/auth/me/`
- `POST /api/v1/auth/change-password/`
- `POST /api/v1/auth/forgot-password/`
- `POST /api/v1/auth/reset-password/`
- `POST /api/v1/auth/verify-email/`
- `GET | POST | PATCH | DELETE /api/v1/addresses/`

### Catalogue & Reviews
- `GET /api/v1/categories/?top_level=true`
- `GET /api/v1/products/?category=&search=&min_price=&max_price=&min_rating=&in_stock=&ordering=&page=`
- `GET /api/v1/products/{slug}/`
- `GET /api/v1/products/{slug}/related/`
- `GET /api/v1/products/compare/?slugs=a,b`
- `GET | POST /api/v1/products/{slug}/reviews/`
- `GET /api/v1/my-reviews/`

### Cart, Wishlist & Recently Viewed
- `GET /api/v1/cart/`
- `POST /api/v1/cart/items/`
- `PATCH | DELETE /api/v1/cart/items/{id}/`
- `POST | DELETE /api/v1/cart/coupon/`
- `GET | POST | DELETE /api/v1/wishlist/`
- `GET | POST /api/v1/recently-viewed/`

### Orders & Payments
- `GET /api/v1/orders/`
- `POST /api/v1/orders/checkout/`
- `GET /api/v1/orders/{order_number}/`
- `POST /api/v1/orders/{order_number}/cancel/`
- `POST /api/v1/orders/{order_number}/return/`
- `GET /api/v1/orders/{order_number}/invoice/` (PDF)
- `POST /api/v1/payments/razorpay/create-order/`
- `POST /api/v1/payments/razorpay/verify/`
- `POST /api/v1/payments/razorpay/simulate-test/` (test mode only)
- `POST /api/v1/payments/razorpay/webhook/`

### Admin (Requires `IsAdminRole`)
- `GET /api/v1/admin/analytics/overview/`
- `CRUD /api/v1/admin/products/`
- `CRUD /api/v1/admin/categories/`
- `GET | PATCH | POST /api/v1/admin/inventory/` (+ `adjust`, `transactions`)
- `GET | PATCH | POST /api/v1/admin/orders/` (+ `update_status`, `shipment`)
- `GET | PATCH /api/v1/admin/returns/`
- `GET | PATCH /api/v1/admin/customers/`
- `CRUD /api/v1/admin/coupons/`
- `GET | PATCH | DELETE /api/v1/admin/reviews/`
- `GET /api/v1/admin/payments/` (+ `refund`)
- `GET /api/v1/admin/audit-logs/`
- `GET | PATCH /api/v1/admin/store-config/`

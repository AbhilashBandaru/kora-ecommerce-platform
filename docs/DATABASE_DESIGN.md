# Database Design

The relational PostgreSQL schema is normalized across domain tables with UUID primary keys (for external resources), foreign-key constraints, check constraints, and targeted query indexes.

## Core Tables
- `users`, `customer_profiles`, `addresses`, `one_time_tokens`
- `categories` (self-referencing `parent`), `products`, `product_variants`, `product_images`, `reviews` (unique per `product + user`)
- `inventory` (check constraints: `quantity_on_hand >= 0`, `quantity_reserved >= 0`), `stock_reservations`, `inventory_transactions`
- `carts`, `cart_items` (unique per `cart + variant + saved_for_later`), `wishlist_items`, `recently_viewed`
- `coupons`, `coupon_usages`, `store_config`
- `orders`, `order_items` (immutable snapshots), `order_status_history`, `shipments`, `return_requests`
- `payments` (unique `provider_order_id`, `provider_payment_id`, `idempotency_key`), `payment_events` (unique `event_id`), `refunds`
- `notifications`, `audit_logs`

## Indexing Strategy
- Composite indexes on `(category_id, is_active)`, `(user_id, -placed_at)`, `(status, -placed_at)`, `(role, is_active)`, `(product_id, status)`.
- Unique indexed lookups on `email`, `slug`, `sku`, `order_number`, `invoice_number`, and `event_id`.

## Transactions & Integrity
- All inventory deductions, reservations, cancellations, coupon redemptions, and payment captures execute inside `@transaction.atomic` with row-level locks (`select_for_update()`).

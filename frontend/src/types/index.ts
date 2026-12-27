export type Role = "customer" | "staff" | "manager" | "admin";

export interface User {
  id: string;
  email: string;
  first_name: string;
  last_name: string;
  full_name: string;
  phone: string;
  role: Role;
  is_admin_role: boolean;
  is_staff_role: boolean;
  email_verified: boolean;
  is_active: boolean;
  mfa_enabled: boolean;
  profile?: {
    avatar_url: string;
    date_of_birth: string | null;
    marketing_opt_in: boolean;
    preferred_currency: string;
    gstin: string;
  };
  created_at: string;
  last_login: string | null;
}

export interface UserSession {
  id: string;
  device_label: string;
  ip_address: string | null;
  is_revoked: boolean;
  is_current: boolean;
  created_at: string;
  last_used_at: string;
}

export interface Address {
  id: string;
  label: string;
  address_type: "home" | "work" | "other";
  recipient_name: string;
  phone: string;
  line1: string;
  line2: string;
  landmark: string;
  city: string;
  state: string;
  postal_code: string;
  country: string;
  is_default_shipping: boolean;
  is_default_billing: boolean;
}

export interface Category {
  id: string;
  name: string;
  slug: string;
  description: string;
  image_url: string;
  parent: string | null;
  sort_order: number;
  is_active: boolean;
  is_featured: boolean;
  product_count: number;
  subcategories: { id: string; name: string; slug: string; image_url: string }[];
}

export interface ColorSwatch {
  color: string;
  hex: string;
  variant_id: string;
}

export interface ProductListItem {
  id: string;
  name: string;
  slug: string;
  sku_prefix: string;
  brand: string;
  category: string;
  category_name: string;
  category_slug: string;
  short_description: string;
  base_price: string;
  compare_at_price: string | null;
  discount_percentage: number;
  tax_rate: string;
  is_featured: boolean;
  is_new_arrival: boolean;
  is_bestseller: boolean;
  is_active: boolean;
  average_rating: string;
  review_count: number;
  primary_image: string;
  in_stock: boolean;
  default_variant_id: string | null;
  color_swatches: ColorSwatch[];
}

export interface ProductVariant {
  id: string;
  sku: string;
  name: string;
  color: string;
  color_hex: string;
  size: string;
  material: string;
  attributes: Record<string, string>;
  price: string;
  compare_at_price: string | null;
  weight_grams: number;
  image_url: string;
  is_default: boolean;
  is_active: boolean;
  quantity_available: number;
  quantity_on_hand: number;
  is_in_stock: boolean;
  is_low_stock: boolean;
}

export interface ProductImage {
  id: string;
  url: string;
  image_url: string;
  alt_text: string;
  is_primary: boolean;
  sort_order: number;
}

export interface Review {
  id: string;
  product: string;
  product_name: string;
  product_slug: string;
  user_name: string;
  rating: number;
  title: string;
  comment: string;
  is_verified_purchase: boolean;
  status: "pending" | "approved" | "rejected";
  helpful_count: number;
  created_at: string;
}

export interface ProductDetail extends ProductListItem {
  description: string;
  highlights: string[];
  specifications: Record<string, string>;
  hsn_code: string;
  tags: string[];
  images: ProductImage[];
  variants: ProductVariant[];
  reviews: Review[];
  created_at: string;
  updated_at: string;
}

export interface PaginatedResponse<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}

export interface CartItem {
  id: string;
  product: string;
  product_name: string;
  product_slug: string;
  variant: string;
  variant_name: string;
  sku: string;
  color: string;
  size: string;
  unit_price: string;
  compare_at_price: string | null;
  tax_rate: string;
  quantity: number;
  saved_for_later: boolean;
  image_url: string;
  line_total: string | number;
  max_quantity: number;
}

export interface Cart {
  id: string;
  session_key: string | null;
  total_items: number;
  items: CartItem[];
  saved_items: CartItem[];
  coupon_code: string;
  coupon_message: string;
  subtotal: string;
  discount_amount: string;
  tax_amount: string;
  cgst_amount: string;
  sgst_amount: string;
  shipping_fee: string;
  free_shipping_threshold: string;
  free_shipping_remaining: string;
  cod_fee: string;
  total_amount: string;
}

export interface WishlistItem {
  id: string;
  product: ProductListItem;
  variant: string | null;
  created_at: string;
}

export interface OrderItem {
  id: string;
  product: string | null;
  variant: string | null;
  product_name: string;
  product_slug: string;
  variant_name: string;
  sku: string;
  hsn_code: string;
  image_url: string;
  unit_price: string;
  quantity: number;
  tax_rate: string;
  tax_amount: string;
  line_total: string;
}

export interface Order {
  id: string;
  order_number: string;
  invoice_number: string;
  customer_email: string;
  customer_name: string;
  status: string;
  status_display: string;
  payment_method: "razorpay" | "cod";
  payment_method_display: string;
  payment_status: string;
  payment_status_display: string;
  shipping_method: "standard" | "express";
  shipping_address: Record<string, string>;
  billing_address: Record<string, string>;
  subtotal: string;
  discount_amount: string;
  coupon_code: string;
  tax_amount: string;
  cgst_amount: string;
  sgst_amount: string;
  shipping_fee: string;
  cod_fee: string;
  total_amount: string;
  currency: string;
  customer_note: string;
  internal_note: string;
  can_cancel: boolean;
  can_return: boolean;
  items: OrderItem[];
  status_history: {
    id: string;
    from_status: string;
    to_status: string;
    note: string;
    actor_email: string;
    created_at: string;
  }[];
  shipment?: {
    id: string;
    carrier: string;
    tracking_number: string;
    tracking_url: string;
    status: string;
    estimated_delivery: string | null;
    shipped_at: string | null;
    delivered_at: string | null;
  };
  return_requests: ReturnRequest[];
  placed_at: string;
  confirmed_at: string | null;
  delivered_at: string | null;
}

export interface ReturnRequest {
  id: string;
  order: string;
  order_number: string;
  customer_email: string;
  reason: string;
  description: string;
  status: string;
  refund_amount: string | null;
  admin_note: string;
  restock_items: boolean;
  created_at: string;
}

export interface StoreConfig {
  store_name: string;
  gst_number: string;
  default_gst_rate: string;
  free_shipping_threshold: string;
  standard_shipping_fee: string;
  express_shipping_fee: string;
  cod_enabled: boolean;
  cod_fee: string;
  cod_max_amount: string;
  support_email: string;
  support_phone: string;
}

export interface Coupon {
  id?: string;
  code: string;
  title: string;
  description: string;
  discount_type: "percentage" | "fixed";
  discount_value: string;
  min_order_amount: string;
  max_discount_amount?: string | null;
  usage_limit?: number | null;
  per_user_limit?: number;
  used_count?: number;
  expires_at?: string | null;
  is_active?: boolean;
}

export interface DashboardOverview {
  kpis: {
    revenue_total: string;
    revenue_period: string;
    paid_revenue: string;
    orders_total: number;
    orders_period: number;
    pending_orders: number;
    pending_returns: number;
    avg_order_value: string;
    customers_total: number;
    new_customers: number;
    products_total: number;
    low_stock_count: number;
    out_of_stock_count: number;
    pending_reviews: number;
  };
  sales_series: { date: string; revenue: number; orders: number }[];
  status_breakdown: { status: string; count: number }[];
  top_products: { product_name: string; sku: string; units_sold: number; revenue: number }[];
  category_revenue: { category: string; revenue: number; units: number }[];
  recent_orders: {
    id: string;
    order_number: string;
    customer_name: string;
    customer_email: string;
    status: string;
    status_display: string;
    payment_status: string;
    total_amount: string;
    placed_at: string;
  }[];
  low_stock_alerts: {
    id: string;
    sku: string;
    product_name: string;
    variant_name: string;
    quantity_available: number;
    low_stock_threshold: number;
  }[];
}

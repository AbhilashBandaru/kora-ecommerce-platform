import { useState } from "react";
import { Link, Route, Routes, useLocation, useParams, useSearchParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  CheckCircle2,
  Download,
  Heart,
  MapPin,
  Package,
  Plus,
  RotateCcw,
  ShieldCheck,
  Smartphone,
  Star,
  Trash2,
  Truck,
  User as UserIcon,
  XCircle,
} from "lucide-react";
import { toast } from "sonner";
import { api } from "@/api/client";
import { Button } from "@/components/ui/button";
import { Input, Textarea } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { formatDate, formatINR, getErrorMessage, getStatusBadgeClass } from "@/lib/utils";
import type { Address, Order, PaginatedResponse, Review, UserSession } from "@/types";

export function AccountPage() {
  const { user, isAuthenticated, loading } = useAuth();
  const location = useLocation();

  if (!loading && !isAuthenticated) {
    return (
      <div className="container py-20 text-center max-w-md space-y-4">
        <UserIcon className="h-10 w-10 mx-auto text-[#8E8A82]" />
        <h1 className="text-2xl font-semibold">Sign in to your account</h1>
        <Button asChild size="lg">
          <Link to="/login?next=/account">Sign in</Link>
        </Button>
      </div>
    );
  }

  const nav = [
    { label: "Profile", path: "/account", icon: UserIcon, exact: true },
    { label: "Security & 2FA", path: "/account/security", icon: ShieldCheck },
    { label: "Orders & Tracking", path: "/account/orders", icon: Package },
    { label: "Address Book", path: "/account/addresses", icon: MapPin },
    { label: "My Reviews", path: "/account/reviews", icon: Star },
    { label: "Wishlist", path: "/wishlist", icon: Heart },
  ];

  return (
    <div className="container py-10">
      <div className="mb-8">
        <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#B45309]">Customer Portal</p>
        <h1 className="text-3xl font-semibold tracking-tight mt-1">Hello, {user?.first_name}</h1>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-[240px_1fr] gap-8">
        <aside className="space-y-1">
          {nav.map(({ label, path, icon: Icon, exact }) => {
            const active = exact ? location.pathname === path : location.pathname.startsWith(path);
            return (
              <Link
                key={path}
                to={path}
                className={`flex items-center gap-3 rounded-2xl px-4 py-3 text-sm font-medium transition-colors ${
                  active ? "bg-[#141413] text-white" : "hover:bg-[#F0EEE9] text-[#44423E]"
                }`}
              >
                <Icon className="h-4 w-4" />
                {label}
              </Link>
            );
          })}
        </aside>

        <div>
          <Routes>
            <Route index element={<ProfileTab />} />
            <Route path="security" element={<SecurityTab />} />
            <Route path="orders" element={<OrdersListTab />} />
            <Route path="orders/:orderNumber" element={<OrderDetailTab />} />
            <Route path="addresses" element={<AddressesTab />} />
            <Route path="reviews" element={<MyReviewsTab />} />
          </Routes>
        </div>
      </div>
    </div>
  );
}

function ProfileTab() {
  const { user, refreshUser } = useAuth();
  const [form, setForm] = useState({
    first_name: user?.first_name || "",
    last_name: user?.last_name || "",
    phone: user?.phone || "",
    gstin: user?.profile?.gstin || "",
    marketing_opt_in: Boolean(user?.profile?.marketing_opt_in),
  });
  const [saving, setSaving] = useState(false);

  const [pw, setPw] = useState({ current_password: "", new_password: "", new_password_confirm: "" });

  const saveProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      await api.patch("/auth/me/", form);
      await refreshUser();
      toast.success("Profile updated");
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/auth/change-password/", pw);
      setPw({ current_password: "", new_password: "", new_password_confirm: "" });
      toast.success("Password updated successfully");
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={saveProfile} className="rounded-3xl border border-[#E5E2DC] bg-white p-6 space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-semibold">Profile Details</h2>
          <span className="text-xs rounded-full bg-[#F5F4F0] px-3 py-1 font-medium text-[#5A5751]">
            {user?.email}
          </span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <Input placeholder="First name" value={form.first_name} onChange={(e) => setForm({ ...form, first_name: e.target.value })} />
          <Input placeholder="Last name" value={form.last_name} onChange={(e) => setForm({ ...form, last_name: e.target.value })} />
          <Input placeholder="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
          <Input placeholder="Optional GSTIN (for B2B invoices)" value={form.gstin} onChange={(e) => setForm({ ...form, gstin: e.target.value.toUpperCase() })} />
        </div>
        <label className="flex items-center gap-2 text-sm text-[#4F4C46]">
          <input
            type="checkbox"
            checked={form.marketing_opt_in}
            onChange={(e) => setForm({ ...form, marketing_opt_in: e.target.checked })}
            className="h-4 w-4 rounded accent-[#141413]"
          />
          Receive updates about new releases and studio offers
        </label>
        <Button type="submit" disabled={saving}>{saving ? "Saving..." : "Save Changes"}</Button>
      </form>

      <form onSubmit={changePassword} className="rounded-3xl border border-[#E5E2DC] bg-white p-6 space-y-4">
        <h2 className="text-lg font-semibold">Security & Password</h2>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <Input type="password" required placeholder="Current password" value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} />
          <Input type="password" required minLength={8} placeholder="New password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} />
          <Input type="password" required minLength={8} placeholder="Confirm new password" value={pw.new_password_confirm} onChange={(e) => setPw({ ...pw, new_password_confirm: e.target.value })} />
        </div>
        <Button type="submit" variant="outline">Update Password</Button>
      </form>
    </div>
  );
}

function OrdersListTab() {
  const { data, isLoading } = useQuery({
    queryKey: ["my-orders"],
    queryFn: async () => (await api.get<PaginatedResponse<Order>>("/orders/")).data,
  });

  if (isLoading) return <p className="text-sm text-[#6B6862]">Loading your orders...</p>;

  const orders = data?.results || [];
  if (orders.length === 0) {
    return (
      <div className="rounded-3xl border border-[#E5E2DC] bg-white p-12 text-center space-y-3">
        <Package className="h-10 w-10 mx-auto text-[#B5B0A8]" />
        <p className="font-semibold text-lg">No orders yet</p>
        <Button asChild><Link to="/shop">Start Shopping</Link></Button>
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {orders.map((order) => (
        <Link
          key={order.id}
          to={`/account/orders/${order.order_number}`}
          className="block rounded-3xl border border-[#E5E2DC] bg-white p-5 hover:border-[#141413]/40 hover:shadow-sm transition-all"
        >
          <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-[#F0EEE9]">
            <div>
              <p className="font-mono text-sm font-semibold">{order.order_number}</p>
              <p className="text-xs text-[#6B6862] mt-0.5">Placed on {formatDate(order.placed_at)}</p>
            </div>
            <div className="flex items-center gap-2">
              <span className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${getStatusBadgeClass(order.status)}`}>
                {order.status_display}
              </span>
              <span className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${getStatusBadgeClass(order.payment_status)}`}>
                {order.payment_status_display}
              </span>
            </div>
          </div>

          <div className="pt-4 flex flex-wrap items-center justify-between gap-4">
            <div className="flex -space-x-2">
              {order.items.slice(0, 4).map((item) => (
                <img
                  key={item.id}
                  src={item.image_url}
                  alt={item.product_name}
                  className="h-12 w-12 rounded-xl object-cover border-2 border-white bg-[#F5F4F0]"
                />
              ))}
            </div>
            <div className="text-right">
              <p className="text-xs text-[#6B6862]">{order.items.reduce((s, i) => s + i.quantity, 0)} item(s)</p>
              <p className="text-base font-semibold tabular-nums">{formatINR(order.total_amount, 2)}</p>
            </div>
          </div>
        </Link>
      ))}
    </div>
  );
}

function OrderDetailTab() {
  const { orderNumber } = useParams();
  const [params] = useSearchParams();
  const justConfirmed = params.get("confirmed") === "1";
  const queryClient = useQueryClient();
  const [returnOpen, setReturnOpen] = useState(false);
  const [returnReason, setReturnReason] = useState("damaged");
  const [returnDesc, setReturnDesc] = useState("");

  const { data: order, isLoading } = useQuery({
    queryKey: ["order", orderNumber],
    queryFn: async () => (await api.get<Order>(`/orders/${orderNumber}/`)).data,
    enabled: Boolean(orderNumber),
  });

  if (isLoading || !order) return <p className="text-sm text-[#6B6862]">Loading order details...</p>;

  const downloadInvoice = async () => {
    try {
      const res = await api.get(`/orders/${order.order_number}/invoice/`, { responseType: "blob" });
      const url = URL.createObjectURL(res.data);
      const a = document.createElement("a");
      a.href = url;
      a.download = `${order.invoice_number || order.order_number}.pdf`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const cancelOrder = async () => {
    if (!confirm("Are you sure you want to cancel this order?")) return;
    try {
      await api.post(`/orders/${order.order_number}/cancel/`, { reason: "Cancelled by customer" });
      toast.success("Order cancelled and stock released.");
      queryClient.invalidateQueries({ queryKey: ["order", orderNumber] });
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const submitReturn = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post(`/orders/${order.order_number}/return/`, {
        reason: returnReason,
        description: returnDesc,
      });
      toast.success("Return request submitted!");
      setReturnOpen(false);
      queryClient.invalidateQueries({ queryKey: ["order", orderNumber] });
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      {justConfirmed && (
        <div className="rounded-3xl border border-emerald-200 bg-emerald-50 p-6 flex items-center gap-4">
          <CheckCircle2 className="h-9 w-9 text-emerald-600 shrink-0" />
          <div>
            <h2 className="font-semibold text-emerald-900">Order Confirmed!</h2>
            <p className="text-sm text-emerald-800">
              Thank you for shopping with KORA. Your order <span className="font-mono font-semibold">{order.order_number}</span> is being prepared.
            </p>
          </div>
        </div>
      )}

      <div className="rounded-3xl border border-[#E5E2DC] bg-white p-6 space-y-5">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-[#F0EEE9] pb-4">
          <div>
            <p className="font-mono text-lg font-semibold">{order.order_number}</p>
            <p className="text-xs text-[#6B6862] mt-0.5">
              Placed on {formatDate(order.placed_at)} · Invoice: <span className="font-mono">{order.invoice_number}</span>
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant="outline" onClick={downloadInvoice}>
              <Download className="h-3.5 w-3.5" /> Tax Invoice (PDF)
            </Button>
            {order.can_cancel && (
              <Button size="sm" variant="outline" className="text-rose-600 border-rose-200" onClick={cancelOrder}>
                <XCircle className="h-3.5 w-3.5" /> Cancel Order
              </Button>
            )}
            {order.can_return && (
              <Button size="sm" variant="outline" onClick={() => setReturnOpen((o) => !o)}>
                <RotateCcw className="h-3.5 w-3.5" /> Request Return
              </Button>
            )}
          </div>
        </div>

        <div className="flex flex-wrap gap-2">
          <span className={`rounded-full border px-3 py-1 text-xs font-semibold ${getStatusBadgeClass(order.status)}`}>
            Order: {order.status_display}
          </span>
          <span className={`rounded-full border px-3 py-1 text-xs font-semibold ${getStatusBadgeClass(order.payment_status)}`}>
            Payment: {order.payment_status_display} ({order.payment_method.toUpperCase()})
          </span>
        </div>

        {order.shipment?.tracking_number && (
          <div className="rounded-2xl bg-[#F5F4F0] p-4 flex flex-wrap items-center justify-between gap-3 text-sm">
            <div className="flex items-center gap-2.5">
              <Truck className="h-4 w-4 text-[#B45309]" />
              <span>
                <strong>{order.shipment.carrier}</strong> · Tracking:{" "}
                <span className="font-mono">{order.shipment.tracking_number}</span>
              </span>
            </div>
            <span className="text-xs uppercase tracking-wider font-semibold text-[#6B6862]">
              {order.shipment.status.replace(/_/g, " ")}
            </span>
          </div>
        )}

        {returnOpen && (
          <form onSubmit={submitReturn} className="rounded-2xl border border-amber-200 bg-amber-50/50 p-4 space-y-3">
            <h3 className="text-sm font-semibold">Request a Return</h3>
            <select
              value={returnReason}
              onChange={(e) => setReturnReason(e.target.value)}
              className="w-full h-10 rounded-xl border border-[#DFDCD5] bg-white px-3 text-sm"
            >
              <option value="damaged">Item arrived damaged</option>
              <option value="wrong_item">Wrong item received</option>
              <option value="not_as_described">Not as described</option>
              <option value="size_fit">Size / fit issue</option>
              <option value="changed_mind">Changed mind</option>
            </select>
            <Textarea
              required
              placeholder="Briefly describe the issue..."
              value={returnDesc}
              onChange={(e) => setReturnDesc(e.target.value)}
            />
            <Button type="submit" size="sm">Submit Return Request</Button>
          </form>
        )}

        {/* Line Items */}
        <div className="divide-y divide-[#F0EEE9]">
          {order.items.map((item) => (
            <div key={item.id} className="py-4 flex items-center gap-4">
              <img src={item.image_url} alt={item.product_name} className="h-16 w-16 rounded-xl object-cover bg-[#F5F4F0]" />
              <div className="flex-1">
                <Link to={`/products/${item.product_slug}`} className="font-semibold text-sm hover:underline">
                  {item.product_name}
                </Link>
                <p className="text-xs text-[#6B6862]">
                  {item.variant_name} · Qty {item.quantity} · SKU: <span className="font-mono">{item.sku}</span>
                </p>
              </div>
              <div className="text-right text-sm">
                <p className="font-semibold tabular-nums">{formatINR(item.line_total, 2)}</p>
                <p className="text-[11px] text-[#8E8A82]">incl. {Number(item.tax_rate).toFixed(0)}% GST</p>
              </div>
            </div>
          ))}
        </div>

        {/* Totals & Address */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 pt-4 border-t border-[#F0EEE9]">
          <div className="text-sm space-y-1">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-[#6B6862] mb-2">Delivery Address</h3>
            <p className="font-medium">{order.shipping_address.recipient_name}</p>
            <p className="text-[#5A5751]">{order.shipping_address.line1} {order.shipping_address.line2}</p>
            <p className="text-[#5A5751]">
              {order.shipping_address.city}, {order.shipping_address.state} — {order.shipping_address.postal_code}
            </p>
            <p className="text-[#5A5751]">{order.shipping_address.phone}</p>
          </div>

          <div className="text-sm space-y-1.5">
            <div className="flex justify-between"><span className="text-[#6B6862]">Subtotal</span><span>{formatINR(order.subtotal, 2)}</span></div>
            {Number(order.discount_amount) > 0 && (
              <div className="flex justify-between text-emerald-700"><span>Discount</span><span>- {formatINR(order.discount_amount, 2)}</span></div>
            )}
            <div className="flex justify-between"><span className="text-[#6B6862]">CGST</span><span>{formatINR(order.cgst_amount, 2)}</span></div>
            <div className="flex justify-between"><span className="text-[#6B6862]">SGST</span><span>{formatINR(order.sgst_amount, 2)}</span></div>
            <div className="flex justify-between"><span className="text-[#6B6862]">Shipping</span><span>{formatINR(order.shipping_fee, 2)}</span></div>
            {Number(order.cod_fee) > 0 && (
              <div className="flex justify-between"><span className="text-[#6B6862]">COD Fee</span><span>{formatINR(order.cod_fee, 2)}</span></div>
            )}
            <div className="flex justify-between font-semibold text-base border-t border-[#E5E2DC] pt-2 mt-2">
              <span>Grand Total</span>
              <span className="tabular-nums">{formatINR(order.total_amount, 2)}</span>
            </div>
          </div>
        </div>
      </div>

      {/* Status Timeline */}
      <div className="rounded-3xl border border-[#E5E2DC] bg-white p-6">
        <h3 className="text-base font-semibold mb-4">Order Activity Timeline</h3>
        <div className="space-y-4">
          {order.status_history.map((h) => (
            <div key={h.id} className="flex items-start gap-3">
              <div className="mt-1 h-2.5 w-2.5 rounded-full bg-[#141413] shrink-0" />
              <div>
                <p className="text-sm font-medium capitalize">{h.to_status.replace(/_/g, " ")}</p>
                {h.note && <p className="text-xs text-[#6B6862]">{h.note}</p>}
                <p className="text-[11px] text-[#9C988F] mt-0.5">{formatDate(h.created_at)}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function AddressesTab() {
  const queryClient = useQueryClient();
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({
    label: "Home",
    recipient_name: "",
    phone: "",
    line1: "",
    line2: "",
    city: "",
    state: "",
    postal_code: "",
    is_default_shipping: true,
  });

  const { data: addresses = [] } = useQuery({
    queryKey: ["addresses"],
    queryFn: async () => (await api.get<Address[]>("/addresses/")).data,
  });

  const addAddress = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/addresses/", form);
      queryClient.invalidateQueries({ queryKey: ["addresses"] });
      setShowForm(false);
      toast.success("Address saved");
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <h2 className="text-xl font-semibold">Saved Addresses</h2>
        <Button size="sm" onClick={() => setShowForm((s) => !s)}>
          <Plus className="h-4 w-4" /> Add Address
        </Button>
      </div>

      {showForm && (
        <form onSubmit={addAddress} className="rounded-3xl border border-[#E5E2DC] bg-white p-6 grid grid-cols-1 sm:grid-cols-2 gap-3">
          <Input placeholder="Label (Home / Work)" value={form.label} onChange={(e) => setForm({ ...form, label: e.target.value })} />
          <Input required placeholder="Recipient name" value={form.recipient_name} onChange={(e) => setForm({ ...form, recipient_name: e.target.value })} />
          <Input required placeholder="Phone" value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} />
          <Input required placeholder="PIN code" value={form.postal_code} onChange={(e) => setForm({ ...form, postal_code: e.target.value })} />
          <Input required className="sm:col-span-2" placeholder="Address line 1" value={form.line1} onChange={(e) => setForm({ ...form, line1: e.target.value })} />
          <Input className="sm:col-span-2" placeholder="Address line 2 (optional)" value={form.line2} onChange={(e) => setForm({ ...form, line2: e.target.value })} />
          <Input required placeholder="City" value={form.city} onChange={(e) => setForm({ ...form, city: e.target.value })} />
          <Input required placeholder="State" value={form.state} onChange={(e) => setForm({ ...form, state: e.target.value })} />
          <div className="sm:col-span-2 flex gap-2 pt-2">
            <Button type="submit">Save Address</Button>
            <Button type="button" variant="outline" onClick={() => setShowForm(false)}>Cancel</Button>
          </div>
        </form>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {addresses.map((addr) => (
          <div key={addr.id} className="rounded-3xl border border-[#E5E2DC] bg-white p-5 space-y-2">
            <div className="flex items-center justify-between">
              <span className="rounded-full bg-[#F5F4F0] px-2.5 py-0.5 text-xs font-semibold">{addr.label}</span>
              <button
                onClick={async () => {
                  await api.delete(`/addresses/${addr.id}/`);
                  queryClient.invalidateQueries({ queryKey: ["addresses"] });
                  toast.info("Address deleted");
                }}
                className="text-rose-600 hover:bg-rose-50 p-1.5 rounded-full"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
            <p className="font-semibold text-sm">{addr.recipient_name}</p>
            <p className="text-xs text-[#5A5751] leading-relaxed">
              {addr.line1} {addr.line2}, {addr.city}, {addr.state} — {addr.postal_code}
            </p>
            <p className="text-xs text-[#6B6862]">{addr.phone}</p>
          </div>
        ))}
      </div>
    </div>
  );
}

function SecurityTab() {
  const { user, refreshUser } = useAuth();
  const queryClient = useQueryClient();
  const [setupData, setSetupData] = useState<{ secret: string; otpauth_uri: string; backup_codes: string[] } | null>(null);
  const [totpCode, setTotpCode] = useState("");
  const [disablePassword, setDisablePassword] = useState("");
  const [disableCode, setDisableCode] = useState("");

  const { data: sessions = [] } = useQuery({
    queryKey: ["auth-sessions"],
    queryFn: async () => (await api.get<UserSession[]>("/auth/sessions/")).data,
  });

  const startMfaSetup = async () => {
    try {
      const res = await api.post("/auth/mfa/setup/");
      setSetupData(res.data);
      toast.info("MFA secret generated. Save your backup codes and verify with a 6-digit code.");
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const confirmMfaSetup = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/auth/mfa/verify-setup/", { code: totpCode });
      setSetupData(null);
      setTotpCode("");
      await refreshUser();
      toast.success("Two-factor authentication enabled!");
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const disableMfa = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/auth/mfa/disable/", { password: disablePassword, code: disableCode });
      setDisablePassword("");
      setDisableCode("");
      await refreshUser();
      toast.info("Two-factor authentication disabled.");
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-3xl border border-[#E5E2DC] bg-white p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-lg font-semibold flex items-center gap-2">
              <ShieldCheck className="h-5 w-5 text-[#B45309]" /> Two-Factor Authentication (TOTP)
            </h2>
            <p className="text-xs text-[#6B6862] mt-0.5">
              Protect your account with a 6-digit code from Google Authenticator, 1Password, or Authy.
            </p>
          </div>
          <span className={`rounded-full px-3 py-1 text-xs font-semibold ${user?.mfa_enabled ? "bg-emerald-50 text-emerald-700 border border-emerald-200" : "bg-stone-100 text-stone-600"}`}>
            {user?.mfa_enabled ? "Enabled" : "Not Enabled"}
          </span>
        </div>

        {!user?.mfa_enabled && !setupData && (
          <Button onClick={startMfaSetup}>Enable Two-Factor Auth</Button>
        )}

        {setupData && (
          <form onSubmit={confirmMfaSetup} className="rounded-2xl bg-[#F5F4F0] p-5 space-y-4">
            <div className="text-xs space-y-1">
              <p className="font-semibold text-[#141413]">1. Add this secret key to your authenticator app:</p>
              <code className="block rounded-xl bg-white border border-[#DFDCD5] px-3 py-2 font-mono text-sm select-all">
                {setupData.secret}
              </code>
            </div>
            <div className="text-xs space-y-1.5">
              <p className="font-semibold text-[#141413]">2. Save your one-time recovery backup codes (shown once):</p>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
                {setupData.backup_codes.map((c) => (
                  <code key={c} className="rounded-lg bg-white border border-[#DFDCD5] px-2 py-1.5 text-center font-mono">
                    {c}
                  </code>
                ))}
              </div>
            </div>
            <div className="flex flex-wrap gap-2 pt-1">
              <Input
                required
                placeholder="Enter 6-digit code"
                value={totpCode}
                onChange={(e) => setTotpCode(e.target.value)}
                className="w-48 font-mono tracking-widest"
              />
              <Button type="submit">Verify & Activate</Button>
            </div>
          </form>
        )}

        {user?.mfa_enabled && (
          <form onSubmit={disableMfa} className="grid grid-cols-1 sm:grid-cols-3 gap-3 pt-2 border-t border-[#F0EEE9]">
            <Input type="password" required placeholder="Current password" value={disablePassword} onChange={(e) => setDisablePassword(e.target.value)} />
            <Input required placeholder="6-digit or backup code" value={disableCode} onChange={(e) => setDisableCode(e.target.value)} />
            <Button type="submit" variant="outline" className="text-rose-600 border-rose-200">
              Disable 2FA
            </Button>
          </form>
        )}
      </div>

      <div className="rounded-3xl border border-[#E5E2DC] bg-white p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <h2 className="text-lg font-semibold flex items-center gap-2">
            <Smartphone className="h-5 w-5 text-[#B45309]" /> Active Sessions & Devices
          </h2>
          <Button
            size="sm"
            variant="outline"
            onClick={async () => {
              const res = await api.post("/auth/sessions/revoke-all/");
              toast.success(res.data.detail);
              queryClient.invalidateQueries({ queryKey: ["auth-sessions"] });
            }}
          >
            Sign out other devices
          </Button>
        </div>

        <div className="divide-y divide-[#F0EEE9]">
          {sessions.length === 0 ? (
            <p className="text-sm text-[#6B6862] py-3">No active device sessions found.</p>
          ) : (
            sessions.map((s) => (
              <div key={s.id} className="py-3 flex flex-wrap items-center justify-between gap-3 text-sm">
                <div>
                  <p className="font-medium flex items-center gap-2">
                    {s.device_label}
                    {s.is_current && (
                      <span className="rounded-full bg-emerald-50 text-emerald-700 border border-emerald-200 px-2 py-0.5 text-[10px] font-semibold">
                        This device
                      </span>
                    )}
                  </p>
                  <p className="text-xs text-[#6B6862]">
                    IP: {s.ip_address || "unknown"} · Last active: {formatDate(s.last_used_at)}
                  </p>
                </div>
                {!s.is_current && (
                  <Button
                    size="sm"
                    variant="outline"
                    className="text-rose-600 border-rose-200"
                    onClick={async () => {
                      await api.post(`/auth/sessions/${s.id}/revoke/`);
                      toast.info("Session revoked");
                      queryClient.invalidateQueries({ queryKey: ["auth-sessions"] });
                    }}
                  >
                    Revoke
                  </Button>
                )}
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}

function MyReviewsTab() {
  const { data: reviews = [] } = useQuery({
    queryKey: ["my-reviews"],
    queryFn: async () => (await api.get<Review[]>("/my-reviews/")).data,
  });

  if (reviews.length === 0) {
    return (
      <div className="rounded-3xl border border-[#E5E2DC] bg-white p-12 text-center text-sm text-[#6B6862]">
        You haven&apos;t written any product reviews yet.
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {reviews.map((r) => (
        <div key={r.id} className="rounded-3xl border border-[#E5E2DC] bg-white p-5 space-y-1.5">
          <div className="flex items-center justify-between">
            <Link to={`/products/${r.product_slug}`} className="font-semibold hover:underline">
              {r.product_name}
            </Link>
            <span className="text-xs text-[#8E8A82]">{formatDate(r.created_at)}</span>
          </div>
          <p className="text-amber-500 text-sm">{"★".repeat(r.rating)}{"☆".repeat(5 - r.rating)}</p>
          <p className="font-medium text-sm">{r.title}</p>
          <p className="text-xs text-[#5A5751]">{r.comment}</p>
        </div>
      ))}
    </div>
  );
}

import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  BarChart3,
  Box,
  CreditCard,
  Download,
  FolderTree,
  IndianRupee,
  LayoutDashboard,
  MessageSquare,
  Package,
  Plus,
  RotateCcw,
  ShieldAlert,
  ShoppingCart,
  Tag,
  Trash2,
  Users,
} from "lucide-react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { toast } from "sonner";
import { api } from "@/api/client";
import { AdminActionModal } from "@/components/admin/AdminActionModal";
import { Button } from "@/components/ui/button";
import { Input, Textarea } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { formatDate, formatINR, getErrorMessage, getStatusBadgeClass } from "@/lib/utils";
import type {
  Category,
  Coupon,
  DashboardOverview,
  Order,
  PaginatedResponse,
  ProductListItem,
  ReturnRequest,
  Review,
} from "@/types";

type TabKey =
  | "overview"
  | "orders"
  | "products"
  | "categories"
  | "inventory"
  | "coupons"
  | "customers"
  | "returns"
  | "reviews"
  | "payments"
  | "audit";

export function AdminDashboardPage() {
  const { isAdmin, isAuthenticated, loading } = useAuth();
  const [tab, setTab] = useState<TabKey>("overview");

  if (!loading && (!isAuthenticated || !isAdmin)) {
    return (
      <div className="container py-20 text-center max-w-md space-y-4">
        <ShieldAlert className="h-12 w-12 mx-auto text-rose-500" />
        <h1 className="text-2xl font-semibold">Admin access required</h1>
        <p className="text-sm text-[#6B6862]">
          This console is protected by server-side role-based authorization. Sign in with an administrator account to continue.
        </p>
        <Button asChild>
          <Link to="/login?next=/admin">Sign in as Admin</Link>
        </Button>
      </div>
    );
  }

  const tabs: { id: TabKey; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "orders", label: "Orders", icon: ShoppingCart },
    { id: "products", label: "Products", icon: Package },
    { id: "categories", label: "Categories", icon: FolderTree },
    { id: "inventory", label: "Inventory", icon: Box },
    { id: "coupons", label: "Coupons", icon: Tag },
    { id: "customers", label: "Customers", icon: Users },
    { id: "returns", label: "Returns", icon: RotateCcw },
    { id: "payments", label: "Payments", icon: CreditCard },
    { id: "reviews", label: "Reviews", icon: MessageSquare },
    { id: "audit", label: "Audit Logs", icon: Activity },
  ];

  return (
    <div className="container py-8 space-y-6">
      <div className="flex flex-wrap items-end justify-between gap-4 border-b border-[#E5E2DC] pb-5">
        <div>
          <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#B45309]">
            KORA Operations Console
          </p>
          <h1 className="text-3xl font-semibold tracking-tight mt-1">Admin Dashboard</h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="outline"
            size="sm"
            onClick={async () => {
              try {
                const res = await api.get("/admin/analytics/export/orders/", { responseType: "blob" });
                const url = URL.createObjectURL(res.data);
                const a = document.createElement("a");
                a.href = url;
                a.download = "kora-orders.csv";
                a.click();
                URL.revokeObjectURL(url);
                toast.success("Orders CSV exported");
              } catch (err) {
                toast.error(getErrorMessage(err));
              }
            }}
          >
            <Download className="h-3.5 w-3.5" /> Export Orders CSV
          </Button>
          <Button
            variant="outline"
            size="sm"
            onClick={async () => {
              try {
                const res = await api.get("/admin/analytics/export/inventory/", { responseType: "blob" });
                const url = URL.createObjectURL(res.data);
                const a = document.createElement("a");
                a.href = url;
                a.download = "kora-inventory.csv";
                a.click();
                URL.revokeObjectURL(url);
                toast.success("Inventory CSV exported");
              } catch (err) {
                toast.error(getErrorMessage(err));
              }
            }}
          >
            <Download className="h-3.5 w-3.5" /> Export Inventory CSV
          </Button>
          <Button asChild variant="outline" size="sm">
            <Link to="/shop">View Storefront</Link>
          </Button>
        </div>
      </div>

      <div className="flex gap-2 overflow-x-auto pb-2 scrollbar-thin">
        {tabs.map(({ id, label, icon: Icon }) => (
          <button
            key={id}
            onClick={() => setTab(id)}
            className={`inline-flex shrink-0 items-center gap-2 rounded-full px-4 py-2 text-xs font-semibold transition-all ${
              tab === id
                ? "bg-[#141413] text-white shadow-sm"
                : "bg-white border border-[#E5E2DC] text-[#44423E] hover:border-[#141413]"
            }`}
          >
            <Icon className="h-3.5 w-3.5" />
            {label}
          </button>
        ))}
      </div>

      <div>
        {tab === "overview" && <OverviewPanel onJump={setTab} />}
        {tab === "orders" && <OrdersPanel />}
        {tab === "products" && <ProductsPanel />}
        {tab === "categories" && <CategoriesPanel />}
        {tab === "inventory" && <InventoryPanel />}
        {tab === "coupons" && <CouponsPanel />}
        {tab === "customers" && <CustomersPanel />}
        {tab === "returns" && <ReturnsPanel />}
        {tab === "payments" && <PaymentsPanel />}
        {tab === "reviews" && <ReviewsPanel />}
        {tab === "audit" && <AuditPanel />}
      </div>
    </div>
  );
}

function OverviewPanel({ onJump }: { onJump: (t: TabKey) => void }) {
  const { data, isLoading, isError } = useQuery({
    queryKey: ["admin", "overview"],
    queryFn: async () => (await api.get<DashboardOverview>("/admin/analytics/overview/")).data,
  });

  if (isLoading) return <p className="text-sm text-[#6B6862]">Loading analytics...</p>;
  if (isError || !data) {
    return (
      <div className="rounded-3xl border border-rose-200 bg-rose-50 p-6 text-sm text-rose-700">
        Unable to load dashboard analytics. Please ensure you are signed in as an administrator and refresh.
      </div>
    );
  }

  const kpis = [
    { label: "Total Revenue", value: formatINR(data.kpis.revenue_total), sub: `${formatINR(data.kpis.paid_revenue)} collected`, icon: IndianRupee },
    { label: "Total Orders", value: String(data.kpis.orders_total), sub: `${data.kpis.pending_orders} awaiting fulfillment`, icon: ShoppingCart },
    { label: "Customers", value: String(data.kpis.customers_total), sub: `+${data.kpis.new_customers} in last 30d`, icon: Users },
    { label: "Avg Order Value", value: formatINR(data.kpis.avg_order_value), sub: `${data.kpis.low_stock_count} low-stock SKUs`, icon: BarChart3 },
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {kpis.map(({ label, value, sub, icon: Icon }) => (
          <div key={label} className="rounded-3xl border border-[#E5E2DC] bg-white p-6">
            <div className="flex items-center justify-between text-[#6B6862] mb-3">
              <span className="text-xs font-semibold uppercase tracking-wider">{label}</span>
              <Icon className="h-4 w-4 text-[#B45309]" />
            </div>
            <p className="text-2xl font-bold tracking-tight tabular-nums">{value}</p>
            <p className="text-xs text-[#78746C] mt-1">{sub}</p>
          </div>
        ))}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 rounded-3xl border border-[#E5E2DC] bg-white p-6">
          <h2 className="text-base font-semibold mb-4">Revenue Trend (Last 30 Days)</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.sales_series}>
                <defs>
                  <linearGradient id="revFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="#141413" stopOpacity={0.22} />
                    <stop offset="95%" stopColor="#141413" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" stroke="#ECE9E3" />
                <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#78746C" }} />
                <YAxis tick={{ fontSize: 11, fill: "#78746C" }} />
                <Tooltip formatter={(v: number) => formatINR(v)} />
                <Area type="monotone" dataKey="revenue" stroke="#141413" strokeWidth={2} fill="url(#revFill)" />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="lg:col-span-5 rounded-3xl border border-[#E5E2DC] bg-white p-6">
          <h2 className="text-base font-semibold mb-4">Revenue by Category</h2>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.category_revenue}>
                <CartesianGrid strokeDasharray="3 3" stroke="#ECE9E3" />
                <XAxis dataKey="category" tick={{ fontSize: 11, fill: "#78746C" }} />
                <YAxis tick={{ fontSize: 11, fill: "#78746C" }} />
                <Tooltip formatter={(v: number) => formatINR(v)} />
                <Bar dataKey="revenue" fill="#B45309" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 rounded-3xl border border-[#E5E2DC] bg-white p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold">Recent Orders</h2>
            <button onClick={() => onJump("orders")} className="text-xs font-medium text-[#B45309] hover:underline">
              Manage all →
            </button>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="text-left text-xs text-[#78746C] border-b border-[#F0EEE9]">
                <tr>
                  <th className="py-2 pr-3">Order</th>
                  <th className="py-2 pr-3">Customer</th>
                  <th className="py-2 pr-3">Status</th>
                  <th className="py-2 text-right">Amount</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#F0EEE9]">
                {data.recent_orders.map((o) => (
                  <tr key={o.id}>
                    <td className="py-2.5 pr-3 font-mono text-xs font-semibold">{o.order_number}</td>
                    <td className="py-2.5 pr-3">{o.customer_name}</td>
                    <td className="py-2.5 pr-3">
                      <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${getStatusBadgeClass(o.status)}`}>
                        {o.status_display}
                      </span>
                    </td>
                    <td className="py-2.5 text-right font-semibold tabular-nums">{formatINR(o.total_amount)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        <div className="lg:col-span-5 rounded-3xl border border-[#E5E2DC] bg-white p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-amber-600" /> Low Stock Alerts
            </h2>
            <button onClick={() => onJump("inventory")} className="text-xs font-medium text-[#B45309] hover:underline">
              Restock →
            </button>
          </div>
          <div className="space-y-2.5">
            {data.low_stock_alerts.length === 0 ? (
              <p className="text-sm text-[#6B6862]">All SKUs are well stocked.</p>
            ) : (
              data.low_stock_alerts.map((a) => (
                <div key={a.id} className="flex items-center justify-between rounded-2xl bg-amber-50/70 border border-amber-200 px-4 py-2.5 text-xs">
                  <div>
                    <p className="font-semibold text-[#141413]">{a.product_name}</p>
                    <p className="text-[#6B6862] font-mono">{a.sku} · {a.variant_name}</p>
                  </div>
                  <span className="rounded-full bg-amber-200 px-2.5 py-0.5 font-bold text-amber-950">
                    {a.quantity_available} left
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function OrdersPanel() {
  const queryClient = useQueryClient();
  const [trackingOrder, setTrackingOrder] = useState<Order | null>(null);
  const [carrier, setCarrier] = useState("BlueDart Express");
  const [trackingNumber, setTrackingNumber] = useState("");
  const [savingTrack, setSavingTrack] = useState(false);

  const { data } = useQuery({
    queryKey: ["admin", "orders"],
    queryFn: async () => (await api.get<PaginatedResponse<Order>>("/admin/orders/", { params: { page_size: 50 } })).data,
  });

  const updateStatus = async (orderId: string, status: string) => {
    try {
      await api.post(`/admin/orders/${orderId}/update_status/`, { status, note: "Updated via Admin Console" });
      toast.success(`Order updated to ${status}`);
      queryClient.invalidateQueries({ queryKey: ["admin", "orders"] });
      queryClient.invalidateQueries({ queryKey: ["admin", "overview"] });
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const openTrackingModal = (order: Order) => {
    setTrackingOrder(order);
    setCarrier(order.shipment?.carrier || "BlueDart Express");
    setTrackingNumber(order.shipment?.tracking_number || "");
  };

  const saveTracking = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!trackingOrder || !trackingNumber.trim()) return;
    setSavingTrack(true);
    try {
      await api.patch(`/admin/orders/${trackingOrder.id}/shipment/`, {
        carrier: carrier.trim() || "BlueDart Express",
        tracking_number: trackingNumber.trim(),
        status: "in_transit",
      });
      toast.success("Tracking saved & order marked shipped");
      setTrackingOrder(null);
      queryClient.invalidateQueries({ queryKey: ["admin", "orders"] });
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSavingTrack(false);
    }
  };

  return (
    <>
      <div className="rounded-3xl border border-[#E5E2DC] bg-white overflow-x-auto">
        <table className="w-full min-w-[820px] text-sm">
          <thead className="bg-[#F5F4F0] text-left text-xs uppercase tracking-wider text-[#6B6862]">
            <tr>
              <th className="p-4">Order</th>
              <th className="p-4">Customer</th>
              <th className="p-4">Date</th>
              <th className="p-4">Payment</th>
              <th className="p-4">Status</th>
              <th className="p-4 text-right">Total</th>
              <th className="p-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F0EEE9]">
            {(data?.results || []).map((o) => (
              <tr key={o.id}>
                <td className="p-4 font-mono text-xs font-semibold">{o.order_number}</td>
                <td className="p-4">
                  <p className="font-medium">{o.customer_name}</p>
                  <p className="text-xs text-[#6B6862]">{o.customer_email}</p>
                </td>
                <td className="p-4 text-xs text-[#6B6862]">{formatDate(o.placed_at)}</td>
                <td className="p-4">
                  <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${getStatusBadgeClass(o.payment_status)}`}>
                    {o.payment_status_display}
                  </span>
                </td>
                <td className="p-4">
                  <select
                    value={o.status}
                    onChange={(e) => updateStatus(o.id, e.target.value)}
                    className="h-8 rounded-lg border border-[#DFDCD5] bg-white px-2 text-xs font-medium"
                  >
                    {["pending_payment", "confirmed", "processing", "packed", "shipped", "out_for_delivery", "delivered", "cancelled"].map((s) => (
                      <option key={s} value={s}>{s.replace(/_/g, " ")}</option>
                    ))}
                  </select>
                </td>
                <td className="p-4 text-right font-semibold tabular-nums">{formatINR(o.total_amount, 2)}</td>
                <td className="p-4 text-right">
                  <Button size="sm" variant="outline" onClick={() => openTrackingModal(o)}>
                    {o.shipment?.tracking_number ? "Update Track" : "Add Tracking"}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <AdminActionModal
        open={Boolean(trackingOrder)}
        title="Shipment Tracking"
        description={trackingOrder ? `Update courier details for ${trackingOrder.order_number}` : ""}
        submitLabel="Save Tracking"
        submitting={savingTrack}
        onClose={() => setTrackingOrder(null)}
        onSubmit={saveTracking}
      >
        <Input
          required
          placeholder="Carrier (e.g. BlueDart Express)"
          value={carrier}
          onChange={(e) => setCarrier(e.target.value)}
        />
        <Input
          required
          placeholder="Tracking number (e.g. BD99887766)"
          value={trackingNumber}
          onChange={(e) => setTrackingNumber(e.target.value)}
        />
      </AdminActionModal>
    </>
  );
}

function ProductsPanel() {
  const queryClient = useQueryClient();
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState({
    name: "",
    slug: "",
    sku_prefix: "",
    brand: "KORA",
    category: "",
    short_description: "",
    description: "",
    base_price: "",
    tax_rate: "18.00",
    initial_stock: 25,
    primary_image_url: "",
  });

  const { data: categories = [] } = useQuery({
    queryKey: ["admin", "categories"],
    queryFn: async () => (await api.get<Category[]>("/admin/categories/")).data,
  });

  const { data } = useQuery({
    queryKey: ["admin", "products"],
    queryFn: async () => (await api.get<PaginatedResponse<ProductListItem>>("/admin/products/", { params: { page_size: 50 } })).data,
  });

  const createProduct = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/admin/products/", form);
      toast.success("Product created!");
      setShowCreate(false);
      queryClient.invalidateQueries({ queryKey: ["admin", "products"] });
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Button size="sm" onClick={() => setShowCreate((s) => !s)}>
          <Plus className="h-4 w-4" /> New Product
        </Button>
      </div>

      {showCreate && (
        <form onSubmit={createProduct} className="rounded-3xl border border-[#E5E2DC] bg-white p-6 grid grid-cols-1 sm:grid-cols-2 gap-3">
          <Input required placeholder="Product name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value, slug: e.target.value.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") })} />
          <Input required placeholder="Slug" value={form.slug} onChange={(e) => setForm({ ...form, slug: e.target.value })} />
          <Input required placeholder="SKU prefix (e.g. KORA-NEW-001)" value={form.sku_prefix} onChange={(e) => setForm({ ...form, sku_prefix: e.target.value.toUpperCase() })} />
          <select required value={form.category} onChange={(e) => setForm({ ...form, category: e.target.value })} className="h-11 rounded-xl border border-[#DFDCD5] bg-white px-3 text-sm">
            <option value="">Select category</option>
            {categories.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
          </select>
          <Input required type="number" step="0.01" placeholder="Price (INR)" value={form.base_price} onChange={(e) => setForm({ ...form, base_price: e.target.value })} />
          <Input required type="number" placeholder="Initial Stock" value={form.initial_stock} onChange={(e) => setForm({ ...form, initial_stock: Number(e.target.value) })} />
          <Input className="sm:col-span-2" placeholder="Image URL (https://...)" value={form.primary_image_url} onChange={(e) => setForm({ ...form, primary_image_url: e.target.value })} />
          <Input className="sm:col-span-2" placeholder="Short summary" value={form.short_description} onChange={(e) => setForm({ ...form, short_description: e.target.value })} />
          <Textarea required className="sm:col-span-2" placeholder="Full product description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
          <div className="sm:col-span-2 flex gap-2">
            <Button type="submit">Create Product</Button>
            <Button type="button" variant="outline" onClick={() => setShowCreate(false)}>Cancel</Button>
          </div>
        </form>
      )}

      <div className="rounded-3xl border border-[#E5E2DC] bg-white overflow-x-auto">
        <table className="w-full min-w-[720px] text-sm">
          <thead className="bg-[#F5F4F0] text-left text-xs uppercase tracking-wider text-[#6B6862]">
            <tr>
              <th className="p-4">Product</th>
              <th className="p-4">SKU</th>
              <th className="p-4">Category</th>
              <th className="p-4">Price</th>
              <th className="p-4">Status</th>
              <th className="p-4 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F0EEE9]">
            {(data?.results || []).map((p) => (
              <tr key={p.id}>
                <td className="p-4 flex items-center gap-3">
                  <img src={p.primary_image} alt="" className="h-10 w-10 rounded-lg object-cover bg-[#F5F4F0]" />
                  <span className="font-medium">{p.name}</span>
                </td>
                <td className="p-4 font-mono text-xs">{p.sku_prefix}</td>
                <td className="p-4 text-xs text-[#6B6862]">{p.category_name}</td>
                <td className="p-4 font-semibold tabular-nums">{formatINR(p.base_price)}</td>
                <td className="p-4">
                  <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${p.is_active ? "bg-emerald-50 text-emerald-700" : "bg-stone-100 text-stone-600"}`}>
                    {p.is_active ? "Active" : "Hidden"}
                  </span>
                </td>
                <td className="p-4 text-right">
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={async () => {
                      await api.patch(`/admin/products/${p.id}/`, { is_active: !p.is_active });
                      queryClient.invalidateQueries({ queryKey: ["admin", "products"] });
                    }}
                  >
                    {p.is_active ? "Disable" : "Enable"}
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function CategoriesPanel() {
  const queryClient = useQueryClient();
  const [editing, setEditing] = useState<Category | null>(null);
  const [showModal, setShowModal] = useState(false);
  const [saving, setSaving] = useState(false);
  const [form, setForm] = useState({
    name: "",
    slug: "",
    description: "",
    image_url: "",
    parent: "",
    sort_order: 0,
    is_active: true,
    is_featured: true,
  });

  const { data: categories = [] } = useQuery({
    queryKey: ["admin", "categories"],
    queryFn: async () => (await api.get<Category[]>("/admin/categories/")).data,
  });

  const openCreate = () => {
    setEditing(null);
    setForm({ name: "", slug: "", description: "", image_url: "", parent: "", sort_order: categories.length + 1, is_active: true, is_featured: true });
    setShowModal(true);
  };

  const openEdit = (cat: Category) => {
    setEditing(cat);
    setForm({
      name: cat.name,
      slug: cat.slug,
      description: cat.description || "",
      image_url: cat.image_url || "",
      parent: cat.parent || "",
      sort_order: cat.sort_order,
      is_active: cat.is_active,
      is_featured: cat.is_featured,
    });
    setShowModal(true);
  };

  const saveCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const payload = { ...form, parent: form.parent || null };
      if (editing) {
        await api.patch(`/admin/categories/${editing.id}/`, payload);
        toast.success("Category updated");
      } else {
        await api.post("/admin/categories/", payload);
        toast.success("Category created");
      }
      setShowModal(false);
      queryClient.invalidateQueries({ queryKey: ["admin", "categories"] });
      queryClient.invalidateQueries({ queryKey: ["categories"] });
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const removeCategory = async (cat: Category) => {
    try {
      await api.delete(`/admin/categories/${cat.id}/`);
      toast.info("Category deleted");
      queryClient.invalidateQueries({ queryKey: ["admin", "categories"] });
      queryClient.invalidateQueries({ queryKey: ["categories"] });
    } catch (err) {
      toast.error(getErrorMessage(err, "Cannot delete category that contains products."));
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex justify-end">
        <Button size="sm" onClick={openCreate}>
          <Plus className="h-4 w-4" /> New Category
        </Button>
      </div>

      <div className="rounded-3xl border border-[#E5E2DC] bg-white overflow-x-auto">
        <table className="w-full min-w-[680px] text-sm">
          <thead className="bg-[#F5F4F0] text-left text-xs uppercase tracking-wider text-[#6B6862]">
            <tr>
              <th className="p-4">Name</th>
              <th className="p-4">Slug</th>
              <th className="p-4">Order</th>
              <th className="p-4">Status</th>
              <th className="p-4 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F0EEE9]">
            {categories.map((cat) => (
              <tr key={cat.id}>
                <td className="p-4 font-medium flex items-center gap-3">
                  {cat.image_url && <img src={cat.image_url} alt="" className="h-9 w-9 rounded-lg object-cover bg-[#F5F4F0]" />}
                  <span>{cat.parent ? `↳ ${cat.name}` : cat.name}</span>
                </td>
                <td className="p-4 font-mono text-xs text-[#6B6862]">{cat.slug}</td>
                <td className="p-4 tabular-nums">{cat.sort_order}</td>
                <td className="p-4">
                  <span className={`rounded-full px-2 py-0.5 text-[10px] font-semibold ${cat.is_active ? "bg-emerald-50 text-emerald-700" : "bg-stone-100 text-stone-600"}`}>
                    {cat.is_active ? "Active" : "Hidden"}
                  </span>
                </td>
                <td className="p-4 text-right space-x-2">
                  <Button size="sm" variant="outline" onClick={() => openEdit(cat)}>Edit</Button>
                  <Button size="sm" variant="outline" className="text-rose-600 border-rose-200" onClick={() => removeCategory(cat)}>
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <AdminActionModal
        open={showModal}
        title={editing ? "Edit Category" : "New Category"}
        submitLabel={editing ? "Save Changes" : "Create Category"}
        submitting={saving}
        onClose={() => setShowModal(false)}
        onSubmit={saveCategory}
      >
        <Input
          required
          placeholder="Category name"
          value={form.name}
          onChange={(e) =>
            setForm({
              ...form,
              name: e.target.value,
              slug: editing ? form.slug : e.target.value.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, ""),
            })
          }
        />
        <Input required placeholder="URL slug" value={form.slug} onChange={(e) => setForm({ ...form, slug: e.target.value })} />
        <select value={form.parent} onChange={(e) => setForm({ ...form, parent: e.target.value })} className="w-full h-11 rounded-xl border border-[#DFDCD5] bg-white px-3 text-sm">
          <option value="">Top-level category</option>
          {categories.filter((c) => !c.parent && c.id !== editing?.id).map((c) => (
            <option key={c.id} value={c.id}>Parent: {c.name}</option>
          ))}
        </select>
        <Input placeholder="Image URL (optional)" value={form.image_url} onChange={(e) => setForm({ ...form, image_url: e.target.value })} />
        <Textarea placeholder="Description" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
        <div className="flex items-center gap-4 text-xs">
          <label className="flex items-center gap-1.5">
            <input type="checkbox" checked={form.is_active} onChange={(e) => setForm({ ...form, is_active: e.target.checked })} className="accent-[#141413]" /> Active
          </label>
          <label className="flex items-center gap-1.5">
            <input type="checkbox" checked={form.is_featured} onChange={(e) => setForm({ ...form, is_featured: e.target.checked })} className="accent-[#141413]" /> Featured
          </label>
          <Input type="number" className="w-24 h-9 ml-auto" value={form.sort_order} onChange={(e) => setForm({ ...form, sort_order: Number(e.target.value) })} />
        </div>
      </AdminActionModal>
    </div>
  );
}

function InventoryPanel() {
  const queryClient = useQueryClient();
  const [target, setTarget] = useState<{ id: string; sku: string; product_name: string; quantity_on_hand: number } | null>(null);
  const [newQty, setNewQty] = useState("");
  const [reason, setReason] = useState("restock");
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);

  const { data } = useQuery({
    queryKey: ["admin", "inventory"],
    queryFn: async () => (await api.get<PaginatedResponse<{ id: string; sku: string; product_name: string; variant_name: string; quantity_on_hand: number; quantity_reserved: number; quantity_available: number; is_low_stock: boolean }>>("/admin/inventory/", { params: { page_size: 100 } })).data,
  });

  const openAdjust = (inv: { id: string; sku: string; product_name: string; quantity_on_hand: number }) => {
    setTarget(inv);
    setNewQty(String(inv.quantity_on_hand + 10));
    setReason("restock");
    setNote("");
  };

  const submitAdjust = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!target) return;
    const val = Number(newQty);
    if (Number.isNaN(val) || val < 0) {
      toast.error("Enter a valid non-negative quantity.");
      return;
    }
    setSaving(true);
    try {
      await api.post(`/admin/inventory/${target.id}/adjust/`, {
        quantity_on_hand: val,
        reason,
        note: note.trim() || "Admin console adjustment",
      });
      toast.success("Inventory updated");
      setTarget(null);
      queryClient.invalidateQueries({ queryKey: ["admin", "inventory"] });
      queryClient.invalidateQueries({ queryKey: ["admin", "overview"] });
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <div className="rounded-3xl border border-[#E5E2DC] bg-white overflow-x-auto">
        <table className="w-full min-w-[700px] text-sm">
          <thead className="bg-[#F5F4F0] text-left text-xs uppercase tracking-wider text-[#6B6862]">
            <tr>
              <th className="p-4">SKU</th>
              <th className="p-4">Product / Variant</th>
              <th className="p-4 text-right">On Hand</th>
              <th className="p-4 text-right">Reserved</th>
              <th className="p-4 text-right">Available</th>
              <th className="p-4 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F0EEE9]">
            {(data?.results || []).map((inv) => (
              <tr key={inv.id} className={inv.is_low_stock ? "bg-amber-50/40" : ""}>
                <td className="p-4 font-mono text-xs font-semibold">{inv.sku}</td>
                <td className="p-4">
                  <p className="font-medium">{inv.product_name}</p>
                  <p className="text-xs text-[#6B6862]">{inv.variant_name}</p>
                </td>
                <td className="p-4 text-right tabular-nums">{inv.quantity_on_hand}</td>
                <td className="p-4 text-right tabular-nums text-[#78746C]">{inv.quantity_reserved}</td>
                <td className="p-4 text-right tabular-nums font-semibold">
                  <span className={inv.is_low_stock ? "text-amber-700" : "text-emerald-700"}>{inv.quantity_available}</span>
                </td>
                <td className="p-4 text-right">
                  <Button size="sm" variant="outline" onClick={() => openAdjust(inv)}>Adjust</Button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <AdminActionModal
        open={Boolean(target)}
        title="Adjust Inventory"
        description={target ? `${target.product_name} (${target.sku}) · Current on hand: ${target.quantity_on_hand}` : ""}
        submitLabel="Update Stock"
        submitting={saving}
        onClose={() => setTarget(null)}
        onSubmit={submitAdjust}
      >
        <Input required type="number" min={0} placeholder="New on-hand quantity" value={newQty} onChange={(e) => setNewQty(e.target.value)} />
        <select value={reason} onChange={(e) => setReason(e.target.value)} className="w-full h-11 rounded-xl border border-[#DFDCD5] bg-white px-3 text-sm">
          <option value="restock">Restock</option>
          <option value="adjustment">Manual Adjustment</option>
          <option value="damaged">Damaged / Write-off</option>
        </select>
        <Input placeholder="Optional note" value={note} onChange={(e) => setNote(e.target.value)} />
      </AdminActionModal>
    </>
  );
}

function CouponsPanel() {
  const queryClient = useQueryClient();
  const [form, setForm] = useState({ code: "", title: "", discount_type: "percentage", discount_value: "10", min_order_amount: "999" });
  const { data: coupons = [] } = useQuery({
    queryKey: ["admin", "coupons"],
    queryFn: async () => (await api.get<Coupon[]>("/admin/coupons/")).data,
  });

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/admin/coupons/", form);
      setForm({ code: "", title: "", discount_type: "percentage", discount_value: "10", min_order_amount: "999" });
      queryClient.invalidateQueries({ queryKey: ["admin", "coupons"] });
      toast.success("Coupon created");
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <div className="space-y-6">
      <form onSubmit={create} className="rounded-3xl border border-[#E5E2DC] bg-white p-6 grid grid-cols-1 sm:grid-cols-5 gap-3">
        <Input required placeholder="CODE" value={form.code} onChange={(e) => setForm({ ...form, code: e.target.value.toUpperCase() })} />
        <Input required placeholder="Title" value={form.title} onChange={(e) => setForm({ ...form, title: e.target.value })} />
        <select value={form.discount_type} onChange={(e) => setForm({ ...form, discount_type: e.target.value })} className="h-11 rounded-xl border border-[#DFDCD5] bg-white px-3 text-sm">
          <option value="percentage">Percentage (%)</option>
          <option value="fixed">Fixed (₹)</option>
        </select>
        <Input required type="number" placeholder="Value" value={form.discount_value} onChange={(e) => setForm({ ...form, discount_value: e.target.value })} />
        <Button type="submit">Create Coupon</Button>
      </form>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {coupons.map((c) => (
          <div key={c.id} className="rounded-3xl border border-[#E5E2DC] bg-white p-5 space-y-2">
            <div className="flex items-center justify-between">
              <span className="font-mono font-bold text-sm bg-[#F5F4F0] px-2.5 py-1 rounded-lg">{c.code}</span>
              <button
                onClick={async () => {
                  await api.delete(`/admin/coupons/${c.id}/`);
                  queryClient.invalidateQueries({ queryKey: ["admin", "coupons"] });
                }}
                className="text-rose-600 p-1 hover:bg-rose-50 rounded-full"
              >
                <Trash2 className="h-4 w-4" />
              </button>
            </div>
            <p className="font-semibold text-sm">{c.title}</p>
            <p className="text-xs text-[#6B6862]">
              {c.discount_type === "percentage" ? `${c.discount_value}% off` : `₹${c.discount_value} off`} · Min {formatINR(c.min_order_amount)} · Used {c.used_count ?? 0}x
            </p>
          </div>
        ))}
      </div>
    </div>
  );
}

function CustomersPanel() {
  const { data } = useQuery({
    queryKey: ["admin", "customers"],
    queryFn: async () => (await api.get<PaginatedResponse<{ id: string; email: string; full_name: string; role: string; orders_count: number; total_spent: string; is_active: boolean; created_at: string }>>("/admin/customers/", { params: { page_size: 50 } })).data,
  });
  return (
    <div className="rounded-3xl border border-[#E5E2DC] bg-white overflow-x-auto">
      <table className="w-full min-w-[680px] text-sm">
        <thead className="bg-[#F5F4F0] text-left text-xs uppercase tracking-wider text-[#6B6862]">
          <tr>
            <th className="p-4">Name</th>
            <th className="p-4">Email</th>
            <th className="p-4">Role</th>
            <th className="p-4 text-right">Orders</th>
            <th className="p-4 text-right">Total Spent</th>
            <th className="p-4">Joined</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-[#F0EEE9]">
          {(data?.results || []).map((c) => (
            <tr key={c.id}>
              <td className="p-4 font-medium">{c.full_name}</td>
              <td className="p-4 text-xs text-[#6B6862]">{c.email}</td>
              <td className="p-4"><span className="rounded-full bg-[#F5F4F0] px-2.5 py-0.5 text-[11px] font-semibold uppercase">{c.role}</span></td>
              <td className="p-4 text-right tabular-nums">{c.orders_count}</td>
              <td className="p-4 text-right font-semibold tabular-nums">{formatINR(c.total_spent)}</td>
              <td className="p-4 text-xs text-[#6B6862]">{formatDate(c.created_at)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function ReturnsPanel() {
  const queryClient = useQueryClient();
  const { data } = useQuery({
    queryKey: ["admin", "returns"],
    queryFn: async () => (await api.get<PaginatedResponse<ReturnRequest>>("/admin/returns/")).data,
  });
  const rows = data?.results || [];
  if (rows.length === 0) return <div className="rounded-3xl border border-[#E5E2DC] bg-white p-10 text-center text-sm text-[#6B6862]">No return requests yet.</div>;
  return (
    <div className="space-y-3">
      {rows.map((r) => (
        <div key={r.id} className="rounded-3xl border border-[#E5E2DC] bg-white p-5 flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-mono text-sm font-semibold">{r.order_number} · <span className="font-sans font-normal text-[#6B6862]">{r.customer_email}</span></p>
            <p className="text-sm mt-1">Reason: <strong>{r.reason}</strong> — {r.description}</p>
          </div>
          <div className="flex items-center gap-2">
            <span className={`rounded-full border px-2.5 py-0.5 text-xs font-semibold ${getStatusBadgeClass(r.status)}`}>{r.status}</span>
            <Button size="sm" variant="outline" onClick={async () => {
              await api.patch(`/admin/returns/${r.id}/`, { status: "approved" });
              queryClient.invalidateQueries({ queryKey: ["admin", "returns"] });
              toast.success("Return approved");
            }}>Approve</Button>
          </div>
        </div>
      ))}
    </div>
  );
}

function PaymentsPanel() {
  const queryClient = useQueryClient();
  const [refundTarget, setRefundTarget] = useState<{ id: string; order_number: string; amount: string } | null>(null);
  const [refundAmount, setRefundAmount] = useState("");
  const [refundReason, setRefundReason] = useState("");
  const [saving, setSaving] = useState(false);

  const { data } = useQuery({
    queryKey: ["admin", "payments"],
    queryFn: async () => (await api.get<PaginatedResponse<{ id: string; order_number: string; customer_email: string; provider_order_id: string; provider_payment_id: string; amount: string; status: string; is_simulated: boolean; created_at: string }>>("/admin/payments/")).data,
  });

  const openRefund = (p: { id: string; order_number: string; amount: string }) => {
    setRefundTarget(p);
    setRefundAmount(p.amount);
    setRefundReason("");
  };

  const submitRefund = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!refundTarget) return;
    setSaving(true);
    try {
      await api.post(`/admin/payments/${refundTarget.id}/refund/`, {
        amount: refundAmount,
        reason: refundReason.trim(),
      });
      toast.success("Refund processed (test mode)");
      setRefundTarget(null);
      queryClient.invalidateQueries({ queryKey: ["admin", "payments"] });
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <>
      <div className="rounded-3xl border border-[#E5E2DC] bg-white overflow-x-auto">
        <table className="w-full min-w-[780px] text-sm">
          <thead className="bg-[#F5F4F0] text-left text-xs uppercase tracking-wider text-[#6B6862]">
            <tr>
              <th className="p-4">Order</th>
              <th className="p-4">Razorpay IDs</th>
              <th className="p-4">Status</th>
              <th className="p-4 text-right">Amount</th>
              <th className="p-4 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F0EEE9]">
            {(data?.results || []).map((p) => (
              <tr key={p.id}>
                <td className="p-4">
                  <p className="font-mono text-xs font-semibold">{p.order_number}</p>
                  <p className="text-xs text-[#6B6862]">{p.customer_email}</p>
                </td>
                <td className="p-4 font-mono text-[11px] text-[#5A5751]">
                  <div>{p.provider_order_id || "—"}</div>
                  <div className="text-[#8E8A82]">{p.provider_payment_id || "—"}</div>
                </td>
                <td className="p-4">
                  <span className={`rounded-full border px-2.5 py-0.5 text-[10px] font-semibold ${getStatusBadgeClass(p.status)}`}>{p.status}</span>
                  {p.is_simulated && <span className="ml-1.5 text-[10px] text-amber-700 font-semibold">TEST</span>}
                </td>
                <td className="p-4 text-right font-semibold tabular-nums">{formatINR(p.amount, 2)}</td>
                <td className="p-4 text-right">
                  {p.status === "captured" && (
                    <Button size="sm" variant="outline" onClick={() => openRefund(p)}>Refund</Button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <AdminActionModal
        open={Boolean(refundTarget)}
        title="Process Refund"
        description={refundTarget ? `Issue a full or partial refund for ${refundTarget.order_number}` : ""}
        submitLabel="Confirm Refund"
        submitting={saving}
        onClose={() => setRefundTarget(null)}
        onSubmit={submitRefund}
      >
        <Input
          required
          type="number"
          step="0.01"
          min="0.01"
          max={refundTarget?.amount}
          placeholder="Refund amount (INR)"
          value={refundAmount}
          onChange={(e) => setRefundAmount(e.target.value)}
        />
        <Textarea
          required
          placeholder="Reason for refund"
          value={refundReason}
          onChange={(e) => setRefundReason(e.target.value)}
        />
      </AdminActionModal>
    </>
  );
}

function ReviewsPanel() {
  const queryClient = useQueryClient();
  const { data } = useQuery({
    queryKey: ["admin", "reviews"],
    queryFn: async () => (await api.get<PaginatedResponse<Review>>("/admin/reviews/")).data,
  });

  return (
    <div className="space-y-3">
      {(data?.results || []).map((r) => (
        <div key={r.id} className="rounded-3xl border border-[#E5E2DC] bg-white p-5 flex flex-wrap items-start justify-between gap-4">
          <div className="max-w-2xl">
            <p className="font-semibold text-sm">{r.product_name} · <span className="text-amber-500">{"★".repeat(r.rating)}</span></p>
            <p className="font-medium text-sm mt-1">{r.title}</p>
            <p className="text-xs text-[#5A5751] mt-1">{r.comment}</p>
          </div>
          <div className="flex items-center gap-2">
            <span className={`rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${getStatusBadgeClass(r.status)}`}>{r.status}</span>
            <Button size="sm" variant="outline" onClick={async () => {
              await api.patch(`/admin/reviews/${r.id}/`, { status: r.status === "approved" ? "rejected" : "approved" });
              queryClient.invalidateQueries({ queryKey: ["admin", "reviews"] });
            }}>
              {r.status === "approved" ? "Hide" : "Approve"}
            </Button>
          </div>
        </div>
      ))}
    </div>
  );
}

function AuditPanel() {
  const { data } = useQuery({
    queryKey: ["admin", "audit"],
    queryFn: async () => (await api.get<PaginatedResponse<{ id: string; actor_email: string; action: string; resource_type: string; description: string; ip_address: string; created_at: string }>>("/admin/audit-logs/", { params: { page_size: 40 } })).data,
  });

  return (
    <div className="rounded-3xl border border-[#E5E2DC] bg-white overflow-x-auto">
      <table className="w-full min-w-[740px] text-xs">
        <thead className="bg-[#F5F4F0] text-left uppercase tracking-wider text-[#6B6862]">
          <tr>
            <th className="p-3.5">Time</th>
            <th className="p-3.5">Action</th>
            <th className="p-3.5">Actor</th>
            <th className="p-3.5">Description</th>
            <th className="p-3.5">IP</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-[#F0EEE9]">
          {(data?.results || []).map((log) => (
            <tr key={log.id}>
              <td className="p-3.5 text-[#6B6862]">{formatDate(log.created_at)}</td>
              <td className="p-3.5 font-mono font-semibold text-[#141413]">{log.action}</td>
              <td className="p-3.5">{log.actor_email || "system"}</td>
              <td className="p-3.5 text-[#4F4C46]">{log.description}</td>
              <td className="p-3.5 font-mono text-[#78746C]">{log.ip_address || "—"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

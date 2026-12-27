import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Banknote, CheckCircle2, Lock, MapPin, ShieldCheck, Truck } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/api/client";
import { RazorpayTestModal } from "@/components/checkout/RazorpayTestModal";
import { Button } from "@/components/ui/button";
import { Input, Textarea } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";
import { loadRazorpayCheckoutScript } from "@/lib/razorpay";
import { formatINR, getErrorMessage } from "@/lib/utils";
import type { Address } from "@/types";

export function CheckoutPage() {
  const { user, isAuthenticated, loading: authLoading } = useAuth();
  const { cart, fetchCart, applyCoupon } = useCart();
  const navigate = useNavigate();

  const [shippingMethod, setShippingMethod] = useState<"standard" | "express">("standard");
  const [paymentMethod, setPaymentMethod] = useState<"razorpay" | "cod">("razorpay");
  const [selectedAddressId, setSelectedAddressId] = useState<string>("");
  const [useNewAddress, setUseNewAddress] = useState(false);
  const [couponInput, setCouponInput] = useState("");
  const [customerNote, setCustomerNote] = useState("");
  const [placing, setPlacing] = useState(false);

  const [newAddress, setNewAddress] = useState({
    recipient_name: "",
    phone: "",
    line1: "",
    line2: "",
    city: "",
    state: "",
    postal_code: "",
    country: "India",
  });

  const [rzpSession, setRzpSession] = useState<{
    open: boolean;
    orderNumber: string;
    razorpayOrderId: string;
    amountPaise: number;
    isSimulated: boolean;
  } | null>(null);

  const { data: addresses = [] } = useQuery({
    queryKey: ["addresses"],
    queryFn: async () => (await api.get<Address[]>("/addresses/")).data,
    enabled: isAuthenticated,
  });

  useEffect(() => {
    if (addresses.length > 0 && !selectedAddressId) {
      const def = addresses.find((a) => a.is_default_shipping) || addresses[0];
      setSelectedAddressId(def.id);
    } else if (addresses.length === 0) {
      setUseNewAddress(true);
    }
  }, [addresses, selectedAddressId]);

  useEffect(() => {
    fetchCart({ shipping_method: shippingMethod, payment_method: paymentMethod });
  }, [shippingMethod, paymentMethod, fetchCart]);

  if (!authLoading && !isAuthenticated) {
    return (
      <div className="container py-20 text-center max-w-md space-y-4">
        <Lock className="h-10 w-10 mx-auto text-[#8E8A82]" />
        <h1 className="text-2xl font-semibold">Sign in to complete checkout</h1>
        <p className="text-sm text-[#6B6862]">
          Your bag items are preserved and will merge automatically once you sign in.
        </p>
        <Button asChild size="lg">
          <Link to="/login?next=/checkout">Sign in / Register</Link>
        </Button>
      </div>
    );
  }

  if (!cart || cart.items.length === 0) {
    return (
      <div className="container py-20 text-center max-w-md space-y-4">
        <h1 className="text-2xl font-semibold">Your bag is empty</h1>
        <Button asChild>
          <Link to="/shop">Continue Shopping</Link>
        </Button>
      </div>
    );
  }

  const handlePlaceOrder = async (e: React.FormEvent) => {
    e.preventDefault();
    setPlacing(true);
    try {
      const payload: Record<string, unknown> = {
        shipping_method: shippingMethod,
        payment_method: paymentMethod,
        coupon_code: cart.coupon_code || "",
        customer_note: customerNote,
      };
      if (!useNewAddress && selectedAddressId) {
        payload.shipping_address_id = selectedAddressId;
      } else {
        payload.shipping_address = newAddress;
      }

      const res = await api.post("/orders/checkout/", payload);
      const order = res.data.order;

      if (paymentMethod === "cod") {
        await fetchCart();
        toast.success(`Order ${order.order_number} confirmed!`);
        navigate(`/account/orders/${order.order_number}?confirmed=1`);
        return;
      }

      if (res.data.razorpay) {
        const rzp = res.data.razorpay;
        if (rzp.is_simulated) {
          setRzpSession({
            open: true,
            orderNumber: order.order_number,
            razorpayOrderId: rzp.razorpay_order_id,
            amountPaise: rzp.amount,
            isSimulated: true,
          });
          return;
        }

        // Official Razorpay Checkout SDK flow (never falls back to simulator)
        const loaded = await loadRazorpayCheckoutScript();
        if (!loaded || !window.Razorpay) {
          toast.error("Unable to load Razorpay Checkout SDK. Please check your connection and retry payment from your order page.");
          await fetchCart();
          navigate(`/account/orders/${order.order_number}`);
          return;
        }

        const rzpCheckout = new window.Razorpay({
          key: rzp.key_id,
          amount: rzp.amount,
          currency: rzp.currency || "INR",
          name: "KORA Living",
          description: `Order ${order.order_number}`,
          order_id: rzp.razorpay_order_id,
          prefill: {
            name: user?.full_name || "",
            email: user?.email || "",
            contact: user?.phone || "",
          },
          theme: { color: "#141413" },
          handler: async (paymentResp) => {
            try {
              const verified = await api.post("/payments/razorpay/verify/", {
                razorpay_order_id: paymentResp.razorpay_order_id,
                razorpay_payment_id: paymentResp.razorpay_payment_id,
                razorpay_signature: paymentResp.razorpay_signature,
              });
              await fetchCart();
              toast.success(verified.data.detail || "Payment verified!");
              navigate(`/account/orders/${order.order_number}?confirmed=1`);
            } catch (err) {
              toast.error(getErrorMessage(err, "Payment verification failed."));
              await fetchCart();
              navigate(`/account/orders/${order.order_number}`);
            }
          },
          modal: {
            ondismiss: async () => {
              toast.info("Payment cancelled. You can retry from your order page.");
              await fetchCart();
              navigate(`/account/orders/${order.order_number}`);
            },
          },
        });
        rzpCheckout.on("payment.failed", (failEvt) => {
          toast.error(failEvt.error?.description || "Payment failed. Please try again.");
        });
        rzpCheckout.open();
      }
    } catch (err) {
      toast.error(getErrorMessage(err, "Checkout failed. Please review your details."));
    } finally {
      setPlacing(false);
    }
  };

  const handleSimulateOutcome = async (outcome: "success" | "fail", method: string) => {
    if (!rzpSession) return;
    try {
      const res = await api.post("/payments/razorpay/simulate-test/", {
        razorpay_order_id: rzpSession.razorpayOrderId,
        outcome,
        method,
      });
      await fetchCart();
      setRzpSession(null);
      toast.success(res.data.detail || "Payment verified!");
      navigate(`/account/orders/${rzpSession.orderNumber}?confirmed=1`);
    } catch (err) {
      toast.error(getErrorMessage(err, "Payment failed in test mode."));
      setRzpSession(null);
      await fetchCart();
      navigate(`/account/orders/${rzpSession.orderNumber}`);
    }
  };

  return (
    <div className="container py-10">
      <div className="mb-8">
        <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#B45309]">
          Secure Checkout
        </p>
        <h1 className="text-3xl font-semibold tracking-tight mt-1">Complete Your Order</h1>
      </div>

      <form onSubmit={handlePlaceOrder} className="grid grid-cols-1 lg:grid-cols-12 gap-10">
        <div className="lg:col-span-7 space-y-6">
          {/* Address Step */}
          <section className="rounded-3xl border border-[#E5E2DC] bg-white p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="text-base font-semibold flex items-center gap-2">
                <MapPin className="h-4 w-4 text-[#B45309]" /> 1. Shipping Address
              </h2>
              {addresses.length > 0 && (
                <button
                  type="button"
                  onClick={() => setUseNewAddress((v) => !v)}
                  className="text-xs font-medium text-[#B45309] hover:underline"
                >
                  {useNewAddress ? "Use saved address" : "+ Add new address"}
                </button>
              )}
            </div>

            {!useNewAddress && addresses.length > 0 ? (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                {addresses.map((addr) => {
                  const selected = selectedAddressId === addr.id;
                  return (
                    <button
                      type="button"
                      key={addr.id}
                      onClick={() => setSelectedAddressId(addr.id)}
                      className={`text-left rounded-2xl border p-4 transition-all ${
                        selected
                          ? "border-[#141413] bg-[#F5F4F0] ring-1 ring-[#141413]"
                          : "border-[#E5E2DC] hover:border-[#A8A39A]"
                      }`}
                    >
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-xs font-semibold uppercase tracking-wider">{addr.label}</span>
                        {selected && <CheckCircle2 className="h-4 w-4 text-[#141413]" />}
                      </div>
                      <p className="text-sm font-medium">{addr.recipient_name}</p>
                      <p className="text-xs text-[#6B6862] mt-0.5 leading-relaxed">
                        {addr.line1}
                        {addr.line2 ? `, ${addr.line2}` : ""}, {addr.city}, {addr.state} — {addr.postal_code}
                      </p>
                      <p className="text-xs text-[#6B6862] mt-1">{addr.phone}</p>
                    </button>
                  );
                })}
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <Input
                  required
                  placeholder="Recipient full name"
                  value={newAddress.recipient_name}
                  onChange={(e) => setNewAddress({ ...newAddress, recipient_name: e.target.value })}
                />
                <Input
                  required
                  placeholder="Phone number (+91...)"
                  value={newAddress.phone}
                  onChange={(e) => setNewAddress({ ...newAddress, phone: e.target.value })}
                />
                <Input
                  required
                  className="sm:col-span-2"
                  placeholder="Address line 1 (House / Building / Street)"
                  value={newAddress.line1}
                  onChange={(e) => setNewAddress({ ...newAddress, line1: e.target.value })}
                />
                <Input
                  className="sm:col-span-2"
                  placeholder="Address line 2 / Landmark (optional)"
                  value={newAddress.line2}
                  onChange={(e) => setNewAddress({ ...newAddress, line2: e.target.value })}
                />
                <Input
                  required
                  placeholder="City"
                  value={newAddress.city}
                  onChange={(e) => setNewAddress({ ...newAddress, city: e.target.value })}
                />
                <Input
                  required
                  placeholder="State"
                  value={newAddress.state}
                  onChange={(e) => setNewAddress({ ...newAddress, state: e.target.value })}
                />
                <Input
                  required
                  placeholder="PIN / Postal code"
                  value={newAddress.postal_code}
                  onChange={(e) => setNewAddress({ ...newAddress, postal_code: e.target.value })}
                />
                <Input
                  required
                  placeholder="Country"
                  value={newAddress.country}
                  onChange={(e) => setNewAddress({ ...newAddress, country: e.target.value })}
                />
              </div>
            )}
          </section>

          {/* Shipping Method */}
          <section className="rounded-3xl border border-[#E5E2DC] bg-white p-6 space-y-4">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <Truck className="h-4 w-4 text-[#B45309]" /> 2. Delivery Option
            </h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              {[
                {
                  id: "standard" as const,
                  title: "Standard Delivery",
                  eta: "4–6 business days",
                  fee: Number(cart.free_shipping_remaining) <= 0 ? "FREE" : "₹149",
                },
                {
                  id: "express" as const,
                  title: "Express Air",
                  eta: "1–2 business days",
                  fee: "₹299",
                },
              ].map((opt) => (
                <button
                  type="button"
                  key={opt.id}
                  onClick={() => setShippingMethod(opt.id)}
                  className={`flex items-center justify-between rounded-2xl border p-4 text-left transition-all ${
                    shippingMethod === opt.id
                      ? "border-[#141413] bg-[#F5F4F0] ring-1 ring-[#141413]"
                      : "border-[#E5E2DC] hover:border-[#A8A39A]"
                  }`}
                >
                  <div>
                    <p className="text-sm font-semibold">{opt.title}</p>
                    <p className="text-xs text-[#6B6862] mt-0.5">{opt.eta}</p>
                  </div>
                  <span className="text-sm font-semibold">{opt.fee}</span>
                </button>
              ))}
            </div>
          </section>

          {/* Payment Method */}
          <section className="rounded-3xl border border-[#E5E2DC] bg-white p-6 space-y-4">
            <h2 className="text-base font-semibold flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-[#B45309]" /> 3. Payment Method
            </h2>
            <div className="space-y-3">
              <button
                type="button"
                onClick={() => setPaymentMethod("razorpay")}
                className={`w-full flex items-center justify-between rounded-2xl border p-4 text-left transition-all ${
                  paymentMethod === "razorpay"
                    ? "border-[#141413] bg-[#F5F4F0] ring-1 ring-[#141413]"
                    : "border-[#E5E2DC] hover:border-[#A8A39A]"
                }`}
              >
                <div>
                  <p className="text-sm font-semibold">Razorpay Secure (UPI / Cards / NetBanking)</p>
                  <p className="text-xs text-[#6B6862] mt-0.5">Test mode enabled · Server-verified signature</p>
                </div>
                <ShieldCheck className="h-5 w-5 text-[#0C2340]" />
              </button>

              <button
                type="button"
                onClick={() => setPaymentMethod("cod")}
                className={`w-full flex items-center justify-between rounded-2xl border p-4 text-left transition-all ${
                  paymentMethod === "cod"
                    ? "border-[#141413] bg-[#F5F4F0] ring-1 ring-[#141413]"
                    : "border-[#E5E2DC] hover:border-[#A8A39A]"
                }`}
              >
                <div>
                  <p className="text-sm font-semibold">Cash on Delivery (COD)</p>
                  <p className="text-xs text-[#6B6862] mt-0.5">Pay when delivered · ₹49 convenience fee</p>
                </div>
                <Banknote className="h-5 w-5 text-[#065F46]" />
              </button>
            </div>

            <Textarea
              placeholder="Order delivery note or instructions (optional)"
              value={customerNote}
              onChange={(e) => setCustomerNote(e.target.value)}
              className="min-h-[72px]"
            />
          </section>
        </div>

        {/* Summary */}
        <aside className="lg:col-span-5">
          <div className="sticky top-24 rounded-3xl border border-[#E5E2DC] bg-white p-6 space-y-5">
            <h2 className="text-lg font-semibold">Order Summary</h2>
            <div className="space-y-3 max-h-64 overflow-y-auto pr-1 scrollbar-thin">
              {cart.items.map((item) => (
                <div key={item.id} className="flex items-center gap-3 text-sm">
                  <img src={item.image_url} alt={item.product_name} className="h-14 w-14 rounded-xl object-cover bg-[#F5F4F0]" />
                  <div className="flex-1 min-w-0">
                    <p className="font-medium truncate">{item.product_name}</p>
                    <p className="text-xs text-[#6B6862]">{item.variant_name} × {item.quantity}</p>
                  </div>
                  <span className="font-semibold tabular-nums">{formatINR(item.line_total)}</span>
                </div>
              ))}
            </div>

            <div className="flex gap-2">
              <Input
                placeholder="Apply coupon code"
                value={couponInput}
                onChange={(e) => setCouponInput(e.target.value)}
                className="h-10 uppercase"
              />
              <Button
                type="button"
                variant="secondary"
                className="h-10"
                onClick={async () => {
                  if (couponInput.trim()) {
                    const ok = await applyCoupon(couponInput.trim());
                    if (ok) setCouponInput("");
                  }
                }}
              >
                Apply
              </Button>
            </div>

            <div className="space-y-2 text-sm border-t border-[#F0EEE9] pt-4">
              <div className="flex justify-between text-[#5A5751]">
                <span>Subtotal</span>
                <span className="tabular-nums text-[#141413]">{formatINR(cart.subtotal, 2)}</span>
              </div>
              {Number(cart.discount_amount) > 0 && (
                <div className="flex justify-between text-[#065F46]">
                  <span>Coupon ({cart.coupon_code})</span>
                  <span className="tabular-nums">- {formatINR(cart.discount_amount, 2)}</span>
                </div>
              )}
              <div className="flex justify-between text-[#5A5751]">
                <span>CGST</span>
                <span className="tabular-nums text-[#141413]">{formatINR(cart.cgst_amount, 2)}</span>
              </div>
              <div className="flex justify-between text-[#5A5751]">
                <span>SGST</span>
                <span className="tabular-nums text-[#141413]">{formatINR(cart.sgst_amount, 2)}</span>
              </div>
              <div className="flex justify-between text-[#5A5751]">
                <span>Shipping</span>
                <span className="tabular-nums text-[#141413]">
                  {Number(cart.shipping_fee) === 0 ? "FREE" : formatINR(cart.shipping_fee, 2)}
                </span>
              </div>
              {Number(cart.cod_fee) > 0 && (
                <div className="flex justify-between text-[#5A5751]">
                  <span>COD Fee</span>
                  <span className="tabular-nums text-[#141413]">{formatINR(cart.cod_fee, 2)}</span>
                </div>
              )}
              <div className="flex justify-between text-lg font-semibold border-t border-[#E5E2DC] pt-3">
                <span>Total Payable</span>
                <span className="tabular-nums">{formatINR(cart.total_amount, 2)}</span>
              </div>
            </div>

            <Button type="submit" size="lg" className="w-full" disabled={placing}>
              <Lock className="h-4 w-4" />
              {placing
                ? "Creating secure order..."
                : paymentMethod === "razorpay"
                ? `Pay ${formatINR(cart.total_amount, 2)} with Razorpay`
                : `Place COD Order (${formatINR(cart.total_amount, 2)})`}
            </Button>

            <p className="text-[11px] text-center text-[#8E8A82]">
              Totals are recalculated and verified on the server before payment.
            </p>
          </div>
        </aside>
      </form>

      {rzpSession && (
        <RazorpayTestModal
          open={rzpSession.open}
          orderNumber={rzpSession.orderNumber}
          razorpayOrderId={rzpSession.razorpayOrderId}
          amountPaise={rzpSession.amountPaise}
          customerEmail={user?.email || ""}
          isSimulated={rzpSession.isSimulated}
          onSimulateOutcome={handleSimulateOutcome}
          onCancel={() => {
            setRzpSession(null);
            fetchCart();
            navigate(`/account/orders/${rzpSession.orderNumber}`);
          }}
        />
      )}
    </div>
  );
}

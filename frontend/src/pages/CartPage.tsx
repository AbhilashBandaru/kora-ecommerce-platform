import { useState } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Bookmark, Minus, Plus, ShoppingBag, Tag, Trash2, X } from "lucide-react";
import { useCart } from "@/context/CartContext";
import { formatINR } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/primitives";

export function CartPage() {
  const { cart, updateQuantity, removeItem, toggleSaveForLater, applyCoupon, removeCoupon } = useCart();
  const [couponInput, setCouponInput] = useState("");
  const [applying, setApplying] = useState(false);

  const handleApplyCoupon = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!couponInput.trim()) return;
    setApplying(true);
    const ok = await applyCoupon(couponInput.trim());
    if (ok) setCouponInput("");
    setApplying(false);
  };

  if (!cart || (cart.items.length === 0 && cart.saved_items.length === 0)) {
    return (
      <div className="container py-20 text-center max-w-md">
        <div className="mx-auto h-20 w-20 rounded-full bg-[#F0EEE9] flex items-center justify-center mb-5">
          <ShoppingBag className="h-9 w-9 text-[#8E8A82]" />
        </div>
        <h1 className="text-2xl font-semibold">Your shopping bag is empty</h1>
        <p className="text-sm text-[#6B6862] mt-2">
          Discover thoughtfully crafted essentials across audio, workspace, carry, and lighting.
        </p>
        <Button asChild size="lg" className="mt-7">
          <Link to="/shop">Browse Collection</Link>
        </Button>
      </div>
    );
  }

  return (
    <div className="container py-10 space-y-12">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Shopping Bag</h1>
        <p className="text-sm text-[#6B6862] mt-1">{cart.total_items} item(s) ready for checkout</p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-10">
        <div className="lg:col-span-8 space-y-4">
          {cart.items.map((item) => (
            <div
              key={item.id}
              className="flex flex-col sm:flex-row gap-5 rounded-3xl border border-[#E5E2DC] bg-white p-5"
            >
              <Link
                to={`/products/${item.product_slug}`}
                className="h-28 w-28 shrink-0 overflow-hidden rounded-2xl bg-[#F5F4F0]"
              >
                <img src={item.image_url} alt={item.product_name} className="h-full w-full object-cover" />
              </Link>
              <div className="flex-1 flex flex-col justify-between">
                <div className="flex items-start justify-between gap-4">
                  <div>
                    <Link to={`/products/${item.product_slug}`} className="font-semibold text-base hover:underline">
                      {item.product_name}
                    </Link>
                    <p className="text-xs text-[#6B6862] mt-0.5">
                      {item.variant_name} · SKU: <span className="font-mono">{item.sku}</span>
                    </p>
                    <p className="text-xs text-[#8E8A82] mt-1">
                      {formatINR(item.unit_price)} each (+{Number(item.tax_rate).toFixed(0)}% GST)
                    </p>
                  </div>
                  <p className="text-base font-semibold tabular-nums">{formatINR(item.line_total)}</p>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3 mt-4">
                  <div className="inline-flex items-center rounded-full border border-[#DFDCD5] bg-[#FAFAF8]">
                    <button
                      onClick={() => updateQuantity(item.id, item.quantity - 1)}
                      className="p-2 hover:bg-[#EFECE6] rounded-l-full"
                    >
                      <Minus className="h-3.5 w-3.5" />
                    </button>
                    <span className="px-4 text-sm font-semibold tabular-nums">{item.quantity}</span>
                    <button
                      onClick={() => updateQuantity(item.id, item.quantity + 1)}
                      disabled={item.quantity >= item.max_quantity}
                      className="p-2 hover:bg-[#EFECE6] rounded-r-full disabled:opacity-40"
                    >
                      <Plus className="h-3.5 w-3.5" />
                    </button>
                  </div>

                  <div className="flex items-center gap-4 text-xs">
                    <button
                      onClick={() => toggleSaveForLater(item.id, true)}
                      className="inline-flex items-center gap-1 text-[#6B6862] hover:text-[#141413]"
                    >
                      <Bookmark className="h-3.5 w-3.5" /> Save for later
                    </button>
                    <button
                      onClick={() => removeItem(item.id)}
                      className="inline-flex items-center gap-1 text-rose-600 hover:text-rose-700"
                    >
                      <Trash2 className="h-3.5 w-3.5" /> Remove
                    </button>
                  </div>
                </div>
              </div>
            </div>
          ))}

          {cart.saved_items.length > 0 && (
            <div className="pt-6 space-y-3">
              <h2 className="text-lg font-semibold">Saved for Later ({cart.saved_items.length})</h2>
              {cart.saved_items.map((item) => (
                <div
                  key={item.id}
                  className="flex items-center justify-between gap-4 rounded-2xl border border-[#E5E2DC] bg-[#F5F4F0]/60 p-4"
                >
                  <div className="flex items-center gap-3">
                    <img src={item.image_url} alt={item.product_name} className="h-14 w-14 rounded-xl object-cover" />
                    <div>
                      <p className="text-sm font-semibold">{item.product_name}</p>
                      <p className="text-xs text-[#6B6862]">{item.variant_name} · {formatINR(item.unit_price)}</p>
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <Button size="sm" variant="outline" onClick={() => toggleSaveForLater(item.id, false)}>
                      Move to Bag
                    </Button>
                    <button onClick={() => removeItem(item.id)} className="p-2 text-rose-600 hover:bg-rose-50 rounded-full">
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Summary */}
        <aside className="lg:col-span-4">
          <div className="sticky top-24 rounded-3xl border border-[#E5E2DC] bg-white p-6 space-y-5">
            <h2 className="text-lg font-semibold">Order Summary</h2>

            <form onSubmit={handleApplyCoupon} className="flex gap-2">
              <div className="relative flex-1">
                <Tag className="h-4 w-4 text-[#8E8A82] absolute left-3.5 top-1/2 -translate-y-1/2" />
                <Input
                  placeholder="Promo code (e.g. WELCOME10)"
                  value={couponInput}
                  onChange={(e) => setCouponInput(e.target.value)}
                  className="pl-10 h-10 uppercase"
                />
              </div>
              <Button type="submit" variant="secondary" size="sm" disabled={applying} className="h-10">
                Apply
              </Button>
            </form>

            {cart.coupon_code && (
              <div className="flex items-center justify-between rounded-xl bg-emerald-50 border border-emerald-200 px-3.5 py-2 text-xs text-emerald-800">
                <span className="font-mono font-semibold">{cart.coupon_code} applied</span>
                <button onClick={removeCoupon} className="hover:text-emerald-950">
                  <X className="h-3.5 w-3.5" />
                </button>
              </div>
            )}

            <div className="space-y-2.5 text-sm border-t border-[#F0EEE9] pt-4">
              <div className="flex justify-between text-[#5A5751]">
                <span>Subtotal</span>
                <span className="tabular-nums text-[#141413]">{formatINR(cart.subtotal, 2)}</span>
              </div>
              {Number(cart.discount_amount) > 0 && (
                <div className="flex justify-between text-[#065F46]">
                  <span>Discount</span>
                  <span className="tabular-nums">- {formatINR(cart.discount_amount, 2)}</span>
                </div>
              )}
              <div className="flex justify-between text-[#5A5751]">
                <span>GST (CGST + SGST)</span>
                <span className="tabular-nums text-[#141413]">{formatINR(cart.tax_amount, 2)}</span>
              </div>
              <div className="flex justify-between text-[#5A5751]">
                <span>Shipping</span>
                <span className="tabular-nums text-[#141413]">
                  {Number(cart.shipping_fee) === 0 ? "FREE" : formatINR(cart.shipping_fee, 2)}
                </span>
              </div>
              <div className="flex justify-between text-base font-semibold border-t border-[#E5E2DC] pt-3 mt-2">
                <span>Total</span>
                <span className="tabular-nums">{formatINR(cart.total_amount, 2)}</span>
              </div>
            </div>

            <Button asChild size="lg" className="w-full" disabled={cart.items.length === 0}>
              <Link to="/checkout">
                Proceed to Checkout <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>

            <p className="text-[11px] text-center text-[#8E8A82]">
              GST tax invoice issued upon confirmation · Razorpay Test Mode & COD supported
            </p>
          </div>
        </aside>
      </div>
    </div>
  );
}

import { Link } from "react-router-dom";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowRight, Minus, Plus, ShoppingBag, Trash2, Truck, X } from "lucide-react";
import { useCart } from "@/context/CartContext";
import { formatINR } from "@/lib/utils";
import { Button } from "@/components/ui/button";

export function CartDrawer() {
  const { cart, isDrawerOpen, closeDrawer, updateQuantity, removeItem } = useCart();

  const threshold = Number(cart?.free_shipping_threshold ?? 2999);
  const remaining = Number(cart?.free_shipping_remaining ?? threshold);
  const progress = Math.min(100, Math.max(0, ((threshold - remaining) / threshold) * 100));

  return (
    <AnimatePresence>
      {isDrawerOpen && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-50 bg-black/45 backdrop-blur-[2px] flex justify-end"
          onClick={closeDrawer}
        >
          <motion.aside
            initial={{ x: "100%" }}
            animate={{ x: 0 }}
            exit={{ x: "100%" }}
            transition={{ type: "spring", damping: 32, stiffness: 320 }}
            onClick={(e) => e.stopPropagation()}
            className="h-full w-full max-w-md bg-[#FAFAF8] shadow-2xl flex flex-col"
          >
            <div className="flex items-center justify-between px-6 py-5 border-b border-[#E5E2DC] bg-white">
              <div className="flex items-center gap-2.5">
                <ShoppingBag className="h-5 w-5" />
                <h2 className="text-base font-semibold">
                  Your Bag <span className="text-[#6B6862] font-normal">({cart?.total_items ?? 0})</span>
                </h2>
              </div>
              <button onClick={closeDrawer} className="p-2 rounded-full hover:bg-[#F5F4F0]" aria-label="Close bag">
                <X className="h-4 w-4" />
              </button>
            </div>

            {cart && cart.items.length > 0 && (
              <div className="px-6 py-3 bg-[#F5F4F0] border-b border-[#E5E2DC]">
                <div className="flex items-center gap-2 text-xs font-medium text-[#44423E] mb-2">
                  <Truck className="h-3.5 w-3.5 text-[#065F46]" />
                  {remaining <= 0 ? (
                    <span className="text-[#065F46]">You unlocked complimentary shipping!</span>
                  ) : (
                    <span>Add {formatINR(remaining)} more for free shipping</span>
                  )}
                </div>
                <div className="h-1.5 w-full rounded-full bg-[#DFDCD5] overflow-hidden">
                  <div
                    className="h-full rounded-full bg-[#065F46] transition-all duration-500"
                    style={{ width: `${progress}%` }}
                  />
                </div>
              </div>
            )}

            <div className="flex-1 overflow-y-auto px-6 py-5 space-y-4 scrollbar-thin">
              {!cart || cart.items.length === 0 ? (
                <div className="h-full flex flex-col items-center justify-center text-center py-12">
                  <div className="h-16 w-16 rounded-full bg-[#F0EEE9] flex items-center justify-center mb-4">
                    <ShoppingBag className="h-7 w-7 text-[#8E8A82]" />
                  </div>
                  <p className="font-semibold text-[#141413]">Your bag is empty</p>
                  <p className="text-sm text-[#6B6862] mt-1 max-w-[240px]">
                    Explore our curated essentials and add something enduring.
                  </p>
                  <Button asChild className="mt-6" onClick={closeDrawer}>
                    <Link to="/shop">Explore Collection</Link>
                  </Button>
                </div>
              ) : (
                cart.items.map((item) => (
                  <div
                    key={item.id}
                    className="flex gap-4 rounded-2xl border border-[#EAE7E1] bg-white p-3.5"
                  >
                    <Link
                      to={`/products/${item.product_slug}`}
                      onClick={closeDrawer}
                      className="h-20 w-20 shrink-0 overflow-hidden rounded-xl bg-[#F5F4F0]"
                    >
                      <img src={item.image_url} alt={item.product_name} className="h-full w-full object-cover" />
                    </Link>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-start justify-between gap-2">
                        <Link
                          to={`/products/${item.product_slug}`}
                          onClick={closeDrawer}
                          className="text-sm font-semibold text-[#141413] leading-tight line-clamp-1 hover:underline"
                        >
                          {item.product_name}
                        </Link>
                        <button
                          onClick={() => removeItem(item.id)}
                          aria-label="Remove item"
                          className="text-[#8E8A82] hover:text-rose-600 p-0.5"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                      <p className="text-xs text-[#6B6862] mt-0.5">{item.variant_name}</p>
                      <div className="flex items-center justify-between mt-3">
                        <div className="inline-flex items-center rounded-full border border-[#DFDCD5] bg-[#FAFAF8]">
                          <button
                            onClick={() => updateQuantity(item.id, item.quantity - 1)}
                            className="p-1.5 hover:bg-[#EFECE6] rounded-l-full"
                            aria-label="Decrease quantity"
                          >
                            <Minus className="h-3 w-3" />
                          </button>
                          <span className="px-2.5 text-xs font-semibold tabular-nums">{item.quantity}</span>
                          <button
                            onClick={() => updateQuantity(item.id, item.quantity + 1)}
                            disabled={item.quantity >= item.max_quantity}
                            className="p-1.5 hover:bg-[#EFECE6] rounded-r-full disabled:opacity-40"
                            aria-label="Increase quantity"
                          >
                            <Plus className="h-3 w-3" />
                          </button>
                        </div>
                        <span className="text-sm font-semibold tabular-nums">
                          {formatINR(item.line_total)}
                        </span>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>

            {cart && cart.items.length > 0 && (
              <div className="border-t border-[#E5E2DC] bg-white p-6 space-y-3">
                <div className="flex items-center justify-between text-sm text-[#6B6862]">
                  <span>Subtotal (excl. GST)</span>
                  <span className="font-medium text-[#141413] tabular-nums">{formatINR(cart.subtotal)}</span>
                </div>
                {Number(cart.discount_amount) > 0 && (
                  <div className="flex items-center justify-between text-sm text-[#065F46]">
                    <span>Discount ({cart.coupon_code})</span>
                    <span className="tabular-nums">- {formatINR(cart.discount_amount)}</span>
                  </div>
                )}
                <div className="flex items-center justify-between text-xs text-[#8E8A82]">
                  <span>Estimated GST & shipping calculated at checkout</span>
                </div>
                <div className="grid grid-cols-2 gap-2.5 pt-2">
                  <Button asChild variant="outline" onClick={closeDrawer}>
                    <Link to="/cart">View Bag</Link>
                  </Button>
                  <Button asChild onClick={closeDrawer}>
                    <Link to="/checkout">
                      Checkout <ArrowRight className="h-4 w-4" />
                    </Link>
                  </Button>
                </div>
              </div>
            )}
          </motion.aside>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

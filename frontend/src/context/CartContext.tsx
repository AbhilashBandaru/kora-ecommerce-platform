import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { toast } from "sonner";
import { api } from "@/api/client";
import { getErrorMessage } from "@/lib/utils";
import type { Cart } from "@/types";
import { useAuth } from "./AuthContext";

interface CartContextValue {
  cart: Cart | null;
  loading: boolean;
  isDrawerOpen: boolean;
  openDrawer: () => void;
  closeDrawer: () => void;
  fetchCart: (opts?: { shipping_method?: string; payment_method?: string }) => Promise<Cart | null>;
  addToCart: (variantId: string, quantity?: number, showDrawer?: boolean) => Promise<void>;
  updateQuantity: (itemId: string, quantity: number) => Promise<void>;
  removeItem: (itemId: string) => Promise<void>;
  toggleSaveForLater: (itemId: string, saved: boolean) => Promise<void>;
  applyCoupon: (code: string) => Promise<boolean>;
  removeCoupon: () => Promise<void>;
}

const CartContext = createContext<CartContextValue | undefined>(undefined);

export function CartProvider({ children }: { children: React.ReactNode }) {
  const { user } = useAuth();
  const [cart, setCart] = useState<Cart | null>(null);
  const [loading, setLoading] = useState(false);
  const [isDrawerOpen, setIsDrawerOpen] = useState(false);

  const fetchCart = useCallback(async (opts?: { shipping_method?: string; payment_method?: string }) => {
    try {
      const res = await api.get<Cart>("/cart/", { params: opts });
      setCart(res.data);
      return res.data;
    } catch {
      return null;
    }
  }, []);

  useEffect(() => {
    fetchCart();
  }, [fetchCart, user?.id]);

  const addToCart = async (variantId: string, quantity = 1, showDrawer = true) => {
    setLoading(true);
    try {
      const res = await api.post<Cart>("/cart/items/", { variant_id: variantId, quantity });
      setCart(res.data);
      toast.success("Added to bag");
      if (showDrawer) setIsDrawerOpen(true);
    } catch (err) {
      toast.error(getErrorMessage(err, "Could not add item to bag."));
    } finally {
      setLoading(false);
    }
  };

  const updateQuantity = async (itemId: string, quantity: number) => {
    try {
      const res = await api.patch<Cart>(`/cart/items/${itemId}/`, { quantity });
      setCart(res.data);
    } catch (err) {
      toast.error(getErrorMessage(err, "Could not update quantity."));
    }
  };

  const removeItem = async (itemId: string) => {
    try {
      const res = await api.delete<Cart>(`/cart/items/${itemId}/`);
      setCart(res.data);
      toast.info("Removed from bag");
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const toggleSaveForLater = async (itemId: string, saved: boolean) => {
    try {
      const res = await api.patch<Cart>(`/cart/items/${itemId}/`, { saved_for_later: saved });
      setCart(res.data);
      toast.success(saved ? "Saved for later" : "Moved back to bag");
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  const applyCoupon = async (code: string) => {
    try {
      const res = await api.post<Cart>("/cart/coupon/", { code });
      setCart(res.data);
      toast.success(`Coupon ${res.data.coupon_code} applied`);
      return true;
    } catch (err) {
      toast.error(getErrorMessage(err, "Invalid coupon code."));
      return false;
    }
  };

  const removeCoupon = async () => {
    try {
      const res = await api.delete<Cart>("/cart/coupon/");
      setCart(res.data);
      toast.info("Coupon removed");
    } catch (err) {
      toast.error(getErrorMessage(err));
    }
  };

  return (
    <CartContext.Provider
      value={{
        cart,
        loading,
        isDrawerOpen,
        openDrawer: () => setIsDrawerOpen(true),
        closeDrawer: () => setIsDrawerOpen(false),
        fetchCart,
        addToCart,
        updateQuantity,
        removeItem,
        toggleSaveForLater,
        applyCoupon,
        removeCoupon,
      }}
    >
      {children}
    </CartContext.Provider>
  );
}

export function useCart() {
  const ctx = useContext(CartContext);
  if (!ctx) throw new Error("useCart must be used inside CartProvider");
  return ctx;
}

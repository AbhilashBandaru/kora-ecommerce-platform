import React, { createContext, useContext, useEffect, useState } from "react";
import { toast } from "sonner";
import type { ProductListItem } from "@/types";

interface CompareContextValue {
  items: ProductListItem[];
  recentlyViewed: ProductListItem[];
  toggleCompare: (product: ProductListItem) => void;
  removeCompare: (slug: string) => void;
  clearCompare: () => void;
  isComparing: (slug: string) => boolean;
  recordRecentlyViewed: (product: ProductListItem) => void;
}

const CompareContext = createContext<CompareContextValue | undefined>(undefined);

const COMPARE_KEY = "kora_compare_items";
const RECENT_KEY = "kora_recently_viewed";

export function CompareProvider({ children }: { children: React.ReactNode }) {
  const [items, setItems] = useState<ProductListItem[]>(() => {
    try {
      return JSON.parse(localStorage.getItem(COMPARE_KEY) || "[]");
    } catch {
      return [];
    }
  });
  const [recentlyViewed, setRecentlyViewed] = useState<ProductListItem[]>(() => {
    try {
      return JSON.parse(localStorage.getItem(RECENT_KEY) || "[]");
    } catch {
      return [];
    }
  });

  useEffect(() => {
    localStorage.setItem(COMPARE_KEY, JSON.stringify(items));
  }, [items]);

  useEffect(() => {
    localStorage.setItem(RECENT_KEY, JSON.stringify(recentlyViewed));
  }, [recentlyViewed]);

  const toggleCompare = (product: ProductListItem) => {
    setItems((prev) => {
      if (prev.some((p) => p.slug === product.slug)) {
        toast.info(`Removed ${product.name} from compare`);
        return prev.filter((p) => p.slug !== product.slug);
      }
      if (prev.length >= 4) {
        toast.error("You can compare up to 4 products at a time.");
        return prev;
      }
      toast.success(`Added ${product.name} to compare`);
      return [...prev, product];
    });
  };

  const removeCompare = (slug: string) => setItems((prev) => prev.filter((p) => p.slug !== slug));
  const clearCompare = () => setItems([]);
  const isComparing = (slug: string) => items.some((p) => p.slug === slug);

  const recordRecentlyViewed = (product: ProductListItem) => {
    setRecentlyViewed((prev) => {
      const next = [product, ...prev.filter((p) => p.slug !== product.slug)];
      return next.slice(0, 8);
    });
  };

  return (
    <CompareContext.Provider
      value={{
        items,
        recentlyViewed,
        toggleCompare,
        removeCompare,
        clearCompare,
        isComparing,
        recordRecentlyViewed,
      }}
    >
      {children}
    </CompareContext.Provider>
  );
}

export function useCompare() {
  const ctx = useContext(CompareContext);
  if (!ctx) throw new Error("useCompare must be used inside CompareProvider");
  return ctx;
}

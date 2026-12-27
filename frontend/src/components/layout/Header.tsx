import React, { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  ChevronDown,
  GitCompareArrows,
  Heart,
  LogOut,
  Menu,
  Package,
  Search,
  ShieldCheck,
  ShoppingBag,
  User as UserIcon,
  X,
} from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { AnimatePresence, motion } from "framer-motion";
import { api } from "@/api/client";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";
import { useCompare } from "@/context/CompareContext";
import { formatINR } from "@/lib/utils";
import type { Category, PaginatedResponse, ProductListItem } from "@/types";
import { Button } from "@/components/ui/button";

export function Header() {
  const { user, isAuthenticated, isAdmin, logout } = useAuth();
  const { cart, openDrawer } = useCart();
  const { items: compareItems } = useCompare();
  const navigate = useNavigate();

  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchOpen, setSearchOpen] = useState(false);
  const [query, setQuery] = useState("");
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [accountOpen, setAccountOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const t = setTimeout(() => setDebouncedQuery(query.trim()), 200);
    return () => clearTimeout(t);
  }, [query]);

  const { data: suggestions = [] } = useQuery({
    queryKey: ["search-autocomplete", debouncedQuery],
    queryFn: async () =>
      (
        await api.get<PaginatedResponse<ProductListItem>>("/products/", {
          params: { search: debouncedQuery, page_size: 5 },
        })
      ).data.results,
    enabled: searchOpen && debouncedQuery.length >= 2,
  });

  const { data: categories = [] } = useQuery({
    queryKey: ["categories", "top"],
    queryFn: async () => (await api.get<Category[]>("/categories/", { params: { top_level: "true" } })).data,
  });

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 16);
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = query.trim();
    setSearchOpen(false);
    setMobileOpen(false);
    navigate(trimmed ? `/shop?search=${encodeURIComponent(trimmed)}` : "/shop");
  };

  return (
    <>
      <div className="bg-[#141413] text-[#F5F4F0] text-[11px] tracking-[0.06em] uppercase py-2 px-4 text-center">
        Free express shipping on orders over ₹2,999 · Use code{" "}
        <span className="font-mono font-semibold text-amber-300">WELCOME10</span> for 10% off your first order
      </div>

      <header
        className={`sticky top-0 z-40 w-full transition-all duration-300 border-b ${
          scrolled
            ? "bg-[#FAFAF8]/95 backdrop-blur-md border-[#E5E2DC] shadow-[0_1px_12px_rgba(20,20,19,0.04)]"
            : "bg-[#FAFAF8] border-[#ECE9E3]"
        }`}
      >
        <div className="container flex h-[68px] items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <button
              aria-label="Toggle menu"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 -ml-2 rounded-full hover:bg-[#F0EEE9]"
            >
              <Menu className="h-5 w-5" />
            </button>
            <Link to="/" className="flex items-center gap-2 group">
              <span className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-[#141413] text-[#FAFAF8] font-serif text-lg tracking-tight">
                K
              </span>
              <span className="text-[19px] font-semibold tracking-[0.18em] text-[#141413]">
                KORA
              </span>
            </Link>
          </div>

          <nav className="hidden lg:flex items-center gap-7 text-[13.5px] font-medium text-[#44423E]">
            <Link to="/shop" className="hover:text-[#141413] transition-colors">
              Shop All
            </Link>
            {categories.slice(0, 5).map((cat) => (
              <Link
                key={cat.id}
                to={`/shop?category=${cat.slug}`}
                className="hover:text-[#141413] transition-colors"
              >
                {cat.name}
              </Link>
            ))}
          </nav>

          <div className="flex items-center gap-1.5">
            <button
              aria-label="Search products"
              onClick={() => setSearchOpen(true)}
              className="inline-flex h-10 w-10 items-center justify-center rounded-full hover:bg-[#F0EEE9] transition-colors"
            >
              <Search className="h-[18px] w-[18px]" />
            </button>

            {compareItems.length > 0 && (
              <Link
                to="/compare"
                aria-label="Compare products"
                className="relative hidden sm:inline-flex h-10 w-10 items-center justify-center rounded-full hover:bg-[#F0EEE9] transition-colors"
              >
                <GitCompareArrows className="h-[18px] w-[18px]" />
                <span className="absolute right-1 top-1 flex h-4 min-w-4 items-center justify-center rounded-full bg-[#B45309] px-1 text-[10px] font-semibold text-white">
                  {compareItems.length}
                </span>
              </Link>
            )}

            <Link
              to="/wishlist"
              aria-label="Wishlist"
              className="hidden sm:inline-flex h-10 w-10 items-center justify-center rounded-full hover:bg-[#F0EEE9] transition-colors"
            >
              <Heart className="h-[18px] w-[18px]" />
            </Link>

            <div className="relative">
              {isAuthenticated ? (
                <>
                  <button
                    onClick={() => setAccountOpen((o) => !o)}
                    className="inline-flex h-10 items-center gap-1.5 rounded-full px-2.5 hover:bg-[#F0EEE9] transition-colors text-sm font-medium"
                  >
                    <span className="inline-flex h-7 w-7 items-center justify-center rounded-full bg-[#141413] text-white text-xs font-semibold">
                      {(user?.first_name?.[0] || "U").toUpperCase()}
                    </span>
                    <span className="hidden md:inline max-w-[90px] truncate">{user?.first_name}</span>
                    <ChevronDown className="hidden md:inline h-3.5 w-3.5 text-[#6B6862]" />
                  </button>
                  <AnimatePresence>
                    {accountOpen && (
                      <>
                        <div className="fixed inset-0 z-30" onClick={() => setAccountOpen(false)} />
                        <motion.div
                          initial={{ opacity: 0, y: 6, scale: 0.98 }}
                          animate={{ opacity: 1, y: 0, scale: 1 }}
                          exit={{ opacity: 0, y: 4, scale: 0.98 }}
                          transition={{ duration: 0.15 }}
                          className="absolute right-0 mt-2 w-60 rounded-2xl border border-[#E5E2DC] bg-white p-2 shadow-xl z-40"
                        >
                          <div className="px-3 py-2 border-b border-[#F0EEE9] mb-1">
                            <p className="text-sm font-semibold text-[#141413] truncate">{user?.full_name}</p>
                            <p className="text-xs text-[#6B6862] truncate">{user?.email}</p>
                          </div>
                          <Link
                            to="/account"
                            onClick={() => setAccountOpen(false)}
                            className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm hover:bg-[#F5F4F0]"
                          >
                            <UserIcon className="h-4 w-4 text-[#6B6862]" /> My Account
                          </Link>
                          <Link
                            to="/account/security"
                            onClick={() => setAccountOpen(false)}
                            className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm hover:bg-[#F5F4F0]"
                          >
                            <ShieldCheck className="h-4 w-4 text-[#6B6862]" /> Security & 2FA
                          </Link>
                          <Link
                            to="/account/orders"
                            onClick={() => setAccountOpen(false)}
                            className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm hover:bg-[#F5F4F0]"
                          >
                            <Package className="h-4 w-4 text-[#6B6862]" /> Orders & Tracking
                          </Link>
                          <Link
                            to="/wishlist"
                            onClick={() => setAccountOpen(false)}
                            className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm hover:bg-[#F5F4F0]"
                          >
                            <Heart className="h-4 w-4 text-[#6B6862]" /> Wishlist
                          </Link>
                          {isAdmin && (
                            <Link
                              to="/admin"
                              onClick={() => setAccountOpen(false)}
                              className="flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm font-medium text-[#B45309] bg-amber-50/70 hover:bg-amber-50 mt-1"
                            >
                              <ShieldCheck className="h-4 w-4" /> Admin Console
                            </Link>
                          )}
                          <button
                            onClick={async () => {
                              setAccountOpen(false);
                              await logout();
                              navigate("/");
                            }}
                            className="w-full flex items-center gap-2.5 rounded-xl px-3 py-2 text-sm text-rose-600 hover:bg-rose-50 mt-1"
                          >
                            <LogOut className="h-4 w-4" /> Sign out
                          </button>
                        </motion.div>
                      </>
                    )}
                  </AnimatePresence>
                </>
              ) : (
                <Link
                  to="/login"
                  className="inline-flex h-10 items-center gap-1.5 rounded-full px-3 text-sm font-medium hover:bg-[#F0EEE9] transition-colors"
                >
                  <UserIcon className="h-[18px] w-[18px]" />
                  <span className="hidden sm:inline">Sign in</span>
                </Link>
              )}
            </div>

            <button
              aria-label="Open shopping bag"
              onClick={openDrawer}
              className="relative inline-flex h-10 items-center gap-2 rounded-full bg-[#141413] px-3.5 text-[#FAFAF8] hover:bg-[#2A2A27] transition-colors"
            >
              <ShoppingBag className="h-4 w-4" />
              <span className="text-xs font-semibold tabular-nums">{cart?.total_items ?? 0}</span>
            </button>
          </div>
        </div>
      </header>

      {/* Search Overlay */}
      <AnimatePresence>
        {searchOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 bg-black/40 backdrop-blur-sm flex items-start justify-center pt-24 px-4"
            onClick={() => setSearchOpen(false)}
          >
            <motion.form
              initial={{ opacity: 0, y: -16, scale: 0.98 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, y: -10, scale: 0.98 }}
              onClick={(e) => e.stopPropagation()}
              onSubmit={handleSearch}
              className="w-full max-w-2xl rounded-3xl bg-white p-5 shadow-2xl border border-[#E5E2DC]"
            >
              <div className="flex items-center gap-3">
                <Search className="h-5 w-5 text-[#6B6862]" />
                <input
                  autoFocus
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Search headphones, keyboards, backpacks, lamps..."
                  className="flex-1 bg-transparent text-base outline-none placeholder:text-[#9C988F]"
                />
                <button
                  type="button"
                  onClick={() => setSearchOpen(false)}
                  className="p-1.5 rounded-full hover:bg-[#F5F4F0]"
                >
                  <X className="h-4 w-4" />
                </button>
              </div>
              {suggestions.length > 0 && (
                <div className="mt-4 pt-3 border-t border-[#F0EEE9] space-y-1">
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-[#8E8A82] px-2 pb-1">
                    Matching Products
                  </p>
                  {suggestions.map((item) => (
                    <Link
                      key={item.id}
                      to={`/products/${item.slug}`}
                      onClick={() => setSearchOpen(false)}
                      className="flex items-center gap-3 rounded-2xl p-2 hover:bg-[#F5F4F0] transition-colors"
                    >
                      <img
                        src={item.primary_image}
                        alt={item.name}
                        className="h-11 w-11 rounded-xl object-cover bg-[#F2F0EB]"
                      />
                      <div className="flex-1 min-w-0">
                        <p className="text-sm font-medium text-[#141413] truncate">{item.name}</p>
                        <p className="text-xs text-[#6B6862]">{item.category_name}</p>
                      </div>
                      <span className="text-sm font-semibold tabular-nums text-[#141413]">
                        {formatINR(item.base_price)}
                      </span>
                    </Link>
                  ))}
                </div>
              )}
              <div className="mt-4 pt-4 border-t border-[#F0EEE9] flex flex-wrap items-center gap-2 text-xs">
                <span className="text-[#8E8A82]">Popular:</span>
                {["ANC Headphones", "Mechanical Keyboard", "Backpack", "Desk Lamp", "Watch"].map((term) => (
                  <button
                    key={term}
                    type="button"
                    onClick={() => {
                      setSearchOpen(false);
                      navigate(`/shop?search=${encodeURIComponent(term)}`);
                    }}
                    className="rounded-full bg-[#F5F4F0] px-3 py-1 hover:bg-[#E7E3DC] transition-colors"
                  >
                    {term}
                  </button>
                ))}
              </div>
            </motion.form>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Mobile Drawer */}
      <AnimatePresence>
        {mobileOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 z-50 bg-black/40 lg:hidden"
            onClick={() => setMobileOpen(false)}
          >
            <motion.div
              initial={{ x: "-100%" }}
              animate={{ x: 0 }}
              exit={{ x: "-100%" }}
              transition={{ type: "spring", damping: 30, stiffness: 300 }}
              onClick={(e) => e.stopPropagation()}
              className="h-full w-80 max-w-[85vw] bg-[#FAFAF8] p-6 shadow-2xl flex flex-col"
            >
              <div className="flex items-center justify-between pb-5 border-b border-[#E5E2DC]">
                <span className="text-lg font-semibold tracking-[0.18em]">KORA</span>
                <button onClick={() => setMobileOpen(false)} className="p-1.5 rounded-full hover:bg-[#F0EEE9]">
                  <X className="h-5 w-5" />
                </button>
              </div>
              <div className="flex flex-col gap-1 py-5 flex-1">
                <Link
                  to="/shop"
                  onClick={() => setMobileOpen(false)}
                  className="rounded-xl px-3 py-2.5 text-base font-medium hover:bg-[#F0EEE9]"
                >
                  Shop All
                </Link>
                {categories.map((cat) => (
                  <Link
                    key={cat.id}
                    to={`/shop?category=${cat.slug}`}
                    onClick={() => setMobileOpen(false)}
                    className="rounded-xl px-3 py-2.5 text-base text-[#44423E] hover:bg-[#F0EEE9]"
                  >
                    {cat.name}
                  </Link>
                ))}
                <div className="my-3 border-t border-[#E5E2DC]" />
                <Link to="/wishlist" onClick={() => setMobileOpen(false)} className="rounded-xl px-3 py-2.5 text-sm hover:bg-[#F0EEE9]">
                  Wishlist
                </Link>
                <Link to="/account/orders" onClick={() => setMobileOpen(false)} className="rounded-xl px-3 py-2.5 text-sm hover:bg-[#F0EEE9]">
                  Track Orders
                </Link>
                {isAdmin && (
                  <Link to="/admin" onClick={() => setMobileOpen(false)} className="rounded-xl px-3 py-2.5 text-sm font-semibold text-[#B45309] hover:bg-amber-50">
                    Admin Console
                  </Link>
                )}
              </div>
              {!isAuthenticated && (
                <Button asChild className="w-full" onClick={() => setMobileOpen(false)}>
                  <Link to="/login">Sign in / Create Account</Link>
                </Button>
              )}
            </motion.div>
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}

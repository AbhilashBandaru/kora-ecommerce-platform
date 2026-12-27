import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { ArrowRight, ArrowUpRight, Sparkles, Star } from "lucide-react";
import { api } from "@/api/client";
import { ProductCard } from "@/components/product/ProductCard";
import { Button } from "@/components/ui/button";
import { useCompare } from "@/context/CompareContext";
import type { Category, PaginatedResponse, ProductListItem } from "@/types";

export function HomePage() {
  const { recentlyViewed } = useCompare();

  const { data: categories = [] } = useQuery({
    queryKey: ["categories", "top"],
    queryFn: async () =>
      (await api.get<Category[]>("/categories/", { params: { top_level: "true" } })).data,
  });

  const { data: featuredData, isLoading: loadingFeatured } = useQuery({
    queryKey: ["products", "featured"],
    queryFn: async () =>
      (await api.get<PaginatedResponse<ProductListItem>>("/products/", { params: { featured: "true", page_size: 8 } })).data,
  });

  const { data: newArrivalsData } = useQuery({
    queryKey: ["products", "new"],
    queryFn: async () =>
      (await api.get<PaginatedResponse<ProductListItem>>("/products/", { params: { new_arrival: "true", page_size: 4 } })).data,
  });

  return (
    <div className="space-y-20 pb-8">
      {/* Editorial Hero */}
      <section className="relative overflow-hidden bg-[#141413] text-[#FAFAF8]">
        <div className="absolute inset-0 opacity-45">
          <img
            src="https://images.unsplash.com/photo-1618221195710-dd6b41faaea6?auto=format&fit=crop&w=1800&q=85"
            alt="Minimal modern interior"
            className="h-full w-full object-cover"
          />
          <div className="absolute inset-0 bg-gradient-to-r from-[#141413] via-[#141413]/85 to-[#141413]/30" />
        </div>

        <div className="container relative py-20 lg:py-28">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.6 }}
            className="max-w-2xl"
          >
            <div className="inline-flex items-center gap-2 rounded-full border border-white/20 bg-white/10 backdrop-blur px-3.5 py-1 text-[11px] uppercase tracking-[0.14em] text-amber-200 mb-6">
              <Sparkles className="h-3.5 w-3.5" /> Autumn Studio Collection 2026
            </div>
            <h1 className="text-4xl sm:text-5xl lg:text-[66px] font-medium leading-[1.04] tracking-tight">
              Objects crafted for{" "}
              <span className="editorial-serif italic font-normal text-amber-200">
                calm focus
              </span>{" "}
              and enduring living.
            </h1>
            <p className="mt-6 text-base sm:text-lg text-[#D6D2C9] leading-relaxed max-w-xl">
              Precision acoustics, machined aluminum workspace hardware, weatherproof carry goods, and wheel-thrown stoneware—delivered across India with GST invoicing.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-3.5">
              <Button asChild size="lg" className="bg-[#FAFAF8] text-[#141413] hover:bg-amber-100">
                <Link to="/shop">
                  Shop Collection <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
              <Button
                asChild
                size="lg"
                variant="outline"
                className="border-white/30 text-white hover:bg-white/10"
              >
                <Link to="/shop?category=audio">Explore Audio</Link>
              </Button>
            </div>
            <div className="mt-10 flex flex-wrap items-center gap-6 text-xs text-[#C7C2B8]">
              <span className="inline-flex items-center gap-1.5">
                <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
                4.9/5 average customer rating
              </span>
              <span>•</span>
              <span>2-Year Studio Warranty</span>
              <span>•</span>
              <span>Free Shipping over ₹2,999</span>
            </div>
          </motion.div>
        </div>
      </section>

      {/* Categories Showcase */}
      <section className="container">
        <div className="flex items-end justify-between mb-8">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#B45309]">
              Browse by department
            </p>
            <h2 className="text-2xl sm:text-3xl font-semibold tracking-tight mt-1">
              Curated Categories
            </h2>
          </div>
          <Link
            to="/shop"
            className="hidden sm:inline-flex items-center gap-1 text-sm font-medium text-[#141413] hover:text-[#B45309] transition-colors"
          >
            View all products <ArrowUpRight className="h-4 w-4" />
          </Link>
        </div>

        <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
          {categories.slice(0, 6).map((cat, idx) => (
            <motion.div
              key={cat.id}
              initial={{ opacity: 0, y: 12 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true }}
              transition={{ delay: idx * 0.05 }}
            >
              <Link
                to={`/shop?category=${cat.slug}`}
                className="group block overflow-hidden rounded-2xl border border-[#EAE7E1] bg-white hover:shadow-md transition-all"
              >
                <div className="aspect-square overflow-hidden bg-[#F2F0EB]">
                  <img
                    src={cat.image_url}
                    alt={cat.name}
                    className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
                  />
                </div>
                <div className="p-3.5 text-center">
                  <p className="text-sm font-semibold text-[#141413]">{cat.name}</p>
                  <p className="text-[11px] text-[#78746C] mt-0.5">Explore</p>
                </div>
              </Link>
            </motion.div>
          ))}
        </div>
      </section>

      {/* Featured Products */}
      <section className="container">
        <div className="flex items-end justify-between mb-8">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#B45309]">
              Signature selection
            </p>
            <h2 className="text-2xl sm:text-3xl font-semibold tracking-tight mt-1">
              Featured Essentials
            </h2>
          </div>
          <Button asChild variant="outline" size="sm">
            <Link to="/shop">Shop All</Link>
          </Button>
        </div>

        {loadingFeatured ? (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-5">
            {Array.from({ length: 4 }).map((_, i) => (
              <div key={i} className="space-y-3 animate-pulse">
                <div className="aspect-[4/5] rounded-2xl bg-[#ECE9E3]" />
                <div className="h-4 w-3/4 rounded bg-[#ECE9E3]" />
                <div className="h-4 w-1/3 rounded bg-[#ECE9E3]" />
              </div>
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-x-5 gap-y-10">
            {featuredData?.results.slice(0, 8).map((p, idx) => (
              <ProductCard key={p.id} product={p} index={idx} />
            ))}
          </div>
        )}
      </section>

      {/* Editorial Split Feature */}
      <section className="container">
        <div className="grid grid-cols-1 lg:grid-cols-2 overflow-hidden rounded-3xl border border-[#E5E2DC] bg-[#F2F0EB]">
          <div className="p-10 sm:p-14 flex flex-col justify-center">
            <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#B45309]">
              Workspace Architecture
            </p>
            <h2 className="mt-3 text-3xl sm:text-4xl font-medium tracking-tight leading-[1.12]">
              Upgrade your desk with{" "}
              <span className="editorial-serif italic font-normal">tactile precision</span>.
            </h2>
            <p className="mt-4 text-[#5A5751] leading-relaxed">
              Pair our CNC-machined Takt 75 mechanical keyboard with pressed merino felt and studio-grade CRI 97+ lighting. Use code{" "}
              <span className="font-mono font-semibold text-[#141413]">STUDIO15</span> for 15% off orders above ₹9,999.
            </p>
            <div className="mt-7">
              <Button asChild size="lg">
                <Link to="/shop?category=workspace">
                  Explore Workspace <ArrowRight className="h-4 w-4" />
                </Link>
              </Button>
            </div>
          </div>
          <div className="min-h-[340px] relative overflow-hidden">
            <img
              src="https://images.unsplash.com/photo-1593062096033-9a26b09da705?auto=format&fit=crop&w=1200&q=85"
              alt="Curated minimalist desk setup"
              className="h-full w-full object-cover"
            />
          </div>
        </div>
      </section>

      {/* New Arrivals */}
      {newArrivalsData && newArrivalsData.results.length > 0 && (
        <section className="container">
          <div className="flex items-end justify-between mb-8">
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-[0.14em] text-[#B45309]">
                Just dropped
              </p>
              <h2 className="text-2xl sm:text-3xl font-semibold tracking-tight mt-1">
                New Arrivals
              </h2>
            </div>
            <Link
              to="/shop?new_arrival=true"
              className="inline-flex items-center gap-1 text-sm font-medium hover:text-[#B45309]"
            >
              See all <ArrowUpRight className="h-4 w-4" />
            </Link>
          </div>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-x-5 gap-y-10">
            {newArrivalsData.results.map((p, idx) => (
              <ProductCard key={p.id} product={p} index={idx} />
            ))}
          </div>
        </section>
      )}

      {/* Recently Viewed */}
      {recentlyViewed.length > 0 && (
        <section className="container">
          <h2 className="text-xl font-semibold tracking-tight mb-6">Recently Viewed</h2>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-x-5 gap-y-8">
            {recentlyViewed.slice(0, 4).map((p, idx) => (
              <ProductCard key={p.id} product={p} index={idx} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

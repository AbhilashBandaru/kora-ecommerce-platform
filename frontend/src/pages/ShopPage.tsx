import { useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Search, SlidersHorizontal, X } from "lucide-react";
import { api } from "@/api/client";
import { ProductCard } from "@/components/product/ProductCard";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/primitives";
import type { Category, PaginatedResponse, ProductListItem } from "@/types";

export function ShopPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [filtersOpen, setFiltersOpen] = useState(false);

  const category = searchParams.get("category") || "";
  const search = searchParams.get("search") || "";
  const ordering = searchParams.get("ordering") || "-is_featured";
  const minPrice = searchParams.get("min_price") || "";
  const maxPrice = searchParams.get("max_price") || "";
  const minRating = searchParams.get("min_rating") || "";
  const inStock = searchParams.get("in_stock") === "true";
  const newArrival = searchParams.get("new_arrival") === "true";
  const page = Number(searchParams.get("page") || 1);

  const [searchInput, setSearchInput] = useState(search);

  const { data: categories = [] } = useQuery({
    queryKey: ["categories", "top"],
    queryFn: async () =>
      (await api.get<Category[]>("/categories/", { params: { top_level: "true" } })).data,
  });

  const { data, isLoading, isError } = useQuery({
    queryKey: ["products", { category, search, ordering, minPrice, maxPrice, minRating, inStock, newArrival, page }],
    queryFn: async () => {
      const params: Record<string, string | number | boolean> = { page, page_size: 12, ordering };
      if (category) params.category = category;
      if (search) params.search = search;
      if (minPrice) params.min_price = minPrice;
      if (maxPrice) params.max_price = maxPrice;
      if (minRating) params.min_rating = minRating;
      if (inStock) params.in_stock = true;
      if (newArrival) params.new_arrival = true;
      return (await api.get<PaginatedResponse<ProductListItem>>("/products/", { params })).data;
    },
  });

  const updateParam = (key: string, value: string) => {
    const next = new URLSearchParams(searchParams);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page");
    setSearchParams(next);
  };

  const clearAll = () => {
    setSearchInput("");
    setSearchParams({});
  };

  const hasFilters = Boolean(category || search || minPrice || maxPrice || minRating || inStock || newArrival);
  const totalPages = data ? Math.ceil(data.count / 12) : 1;

  const FilterPanel = (
    <div className="space-y-7">
      <div>
        <h3 className="text-xs font-semibold uppercase tracking-[0.14em] text-[#141413] mb-3">
          Categories
        </h3>
        <div className="space-y-1">
          <button
            onClick={() => updateParam("category", "")}
            className={`w-full text-left rounded-xl px-3 py-2 text-sm transition-colors ${
              !category ? "bg-[#141413] text-white font-medium" : "hover:bg-[#F0EEE9] text-[#44423E]"
            }`}
          >
            All Products
          </button>
          {categories.map((cat) => (
            <div key={cat.id}>
              <button
                onClick={() => updateParam("category", cat.slug)}
                className={`w-full text-left rounded-xl px-3 py-2 text-sm transition-colors ${
                  category === cat.slug
                    ? "bg-[#141413] text-white font-medium"
                    : "hover:bg-[#F0EEE9] text-[#44423E]"
                }`}
              >
                {cat.name}
              </button>
              {cat.subcategories?.length > 0 && (
                <div className="ml-3 mt-0.5 space-y-0.5">
                  {cat.subcategories.map((sub) => (
                    <button
                      key={sub.id}
                      onClick={() => updateParam("category", sub.slug)}
                      className={`w-full text-left rounded-lg px-3 py-1.5 text-xs transition-colors ${
                        category === sub.slug
                          ? "bg-[#E7E3DC] text-[#141413] font-semibold"
                          : "hover:bg-[#F0EEE9] text-[#6B6862]"
                      }`}
                    >
                      {sub.name}
                    </button>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </div>

      <div>
        <h3 className="text-xs font-semibold uppercase tracking-[0.14em] text-[#141413] mb-3">
          Price Range (₹)
        </h3>
        <div className="grid grid-cols-2 gap-2">
          <Input
            type="number"
            placeholder="Min"
            value={minPrice}
            onChange={(e) => updateParam("min_price", e.target.value)}
            className="h-9 text-xs"
          />
          <Input
            type="number"
            placeholder="Max"
            value={maxPrice}
            onChange={(e) => updateParam("max_price", e.target.value)}
            className="h-9 text-xs"
          />
        </div>
        <div className="flex flex-wrap gap-1.5 mt-2.5">
          {[
            { label: "Under ₹3k", min: "", max: "3000" },
            { label: "₹3k – ₹10k", min: "3000", max: "10000" },
            { label: "₹10k+", min: "10000", max: "" },
          ].map((preset) => (
            <button
              key={preset.label}
              onClick={() => {
                const next = new URLSearchParams(searchParams);
                if (preset.min) next.set("min_price", preset.min);
                else next.delete("min_price");
                if (preset.max) next.set("max_price", preset.max);
                else next.delete("max_price");
                next.delete("page");
                setSearchParams(next);
              }}
              className="rounded-full border border-[#DFDCD5] bg-white px-2.5 py-1 text-[11px] hover:border-[#141413]"
            >
              {preset.label}
            </button>
          ))}
        </div>
      </div>

      <div>
        <h3 className="text-xs font-semibold uppercase tracking-[0.14em] text-[#141413] mb-3">
          Minimum Rating
        </h3>
        <div className="flex gap-2">
          {["4", "4.5"].map((r) => (
            <button
              key={r}
              onClick={() => updateParam("min_rating", minRating === r ? "" : r)}
              className={`rounded-full border px-3 py-1.5 text-xs font-medium ${
                minRating === r
                  ? "border-[#141413] bg-[#141413] text-white"
                  : "border-[#DFDCD5] bg-white hover:border-[#141413]"
              }`}
            >
              {r}★ & up
            </button>
          ))}
        </div>
      </div>

      <label className="flex items-center gap-2.5 text-sm cursor-pointer">
        <input
          type="checkbox"
          checked={inStock}
          onChange={(e) => updateParam("in_stock", e.target.checked ? "true" : "")}
          className="h-4 w-4 rounded accent-[#141413]"
        />
        <span>In stock only</span>
      </label>

      {hasFilters && (
        <Button variant="outline" size="sm" onClick={clearAll} className="w-full">
          <X className="h-3.5 w-3.5" /> Clear All Filters
        </Button>
      )}
    </div>
  );

  return (
    <div className="container py-10">
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 pb-8 border-b border-[#E5E2DC]">
        <div>
          <p className="text-[11px] uppercase tracking-[0.14em] text-[#B45309] font-semibold">
            KORA Catalogue
          </p>
          <h1 className="text-3xl font-semibold tracking-tight mt-1 capitalize">
            {category ? category.replace(/-/g, " ") : newArrival ? "New Arrivals" : "All Products"}
          </h1>
          <p className="text-sm text-[#6B6862] mt-1">
            {data ? `${data.count} curated item${data.count === 1 ? "" : "s"}` : "Loading collection..."}
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              updateParam("search", searchInput.trim());
            }}
            className="relative"
          >
            <Search className="h-4 w-4 text-[#8E8A82] absolute left-3.5 top-1/2 -translate-y-1/2" />
            <Input
              value={searchInput}
              onChange={(e) => setSearchInput(e.target.value)}
              placeholder="Filter by keyword..."
              className="pl-10 h-10 w-56 sm:w-64 rounded-full"
            />
          </form>

          <select
            value={ordering}
            onChange={(e) => updateParam("ordering", e.target.value)}
            className="h-10 rounded-full border border-[#DFDCD5] bg-white px-4 text-sm outline-none focus:border-[#141413]"
          >
            <option value="-is_featured">Featured</option>
            <option value="-created_at">Newest First</option>
            <option value="base_price">Price: Low to High</option>
            <option value="-base_price">Price: High to Low</option>
            <option value="-average_rating">Top Rated</option>
          </select>

          <Button
            variant="outline"
            size="sm"
            onClick={() => setFiltersOpen((o) => !o)}
            className="lg:hidden h-10"
          >
            <SlidersHorizontal className="h-4 w-4" /> Filters
          </Button>
        </div>
      </div>

      {filtersOpen && (
        <div className="lg:hidden mt-6 p-5 rounded-2xl border border-[#E5E2DC] bg-white">
          {FilterPanel}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-[240px_1fr] gap-10 mt-8">
        <aside className="hidden lg:block sticky top-24 self-start">{FilterPanel}</aside>

        <div>
          {isLoading ? (
            <div className="grid grid-cols-2 md:grid-cols-3 gap-6">
              {Array.from({ length: 6 }).map((_, i) => (
                <div key={i} className="space-y-3 animate-pulse">
                  <div className="aspect-[4/5] rounded-2xl bg-[#ECE9E3]" />
                  <div className="h-4 w-3/4 rounded bg-[#ECE9E3]" />
                  <div className="h-4 w-1/3 rounded bg-[#ECE9E3]" />
                </div>
              ))}
            </div>
          ) : isError ? (
            <div className="rounded-2xl border border-rose-200 bg-rose-50 p-10 text-center">
              <p className="font-semibold text-rose-700">Unable to load products.</p>
              <p className="text-sm text-rose-600 mt-1">Please check that the API server is running and try again.</p>
            </div>
          ) : !data || data.results.length === 0 ? (
            <div className="rounded-3xl border border-[#E5E2DC] bg-white p-14 text-center">
              <p className="text-lg font-semibold">No products match those filters</p>
              <p className="text-sm text-[#6B6862] mt-1">Try broadening your price range or clearing your search.</p>
              <Button onClick={clearAll} className="mt-5">
                Reset Filters
              </Button>
            </div>
          ) : (
            <>
              <div className="grid grid-cols-2 md:grid-cols-3 gap-x-5 gap-y-10">
                {data.results.map((p, idx) => (
                  <ProductCard key={p.id} product={p} index={idx} />
                ))}
              </div>

              {totalPages > 1 && (
                <div className="mt-12 flex items-center justify-center gap-2">
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={page <= 1}
                    onClick={() => updateParam("page", String(page - 1))}
                  >
                    Previous
                  </Button>
                  {Array.from({ length: totalPages }).map((_, i) => (
                    <button
                      key={i}
                      onClick={() => updateParam("page", String(i + 1))}
                      className={`h-9 w-9 rounded-full text-sm font-medium transition-colors ${
                        page === i + 1
                          ? "bg-[#141413] text-white"
                          : "hover:bg-[#F0EEE9] text-[#44423E]"
                      }`}
                    >
                      {i + 1}
                    </button>
                  ))}
                  <Button
                    variant="outline"
                    size="sm"
                    disabled={page >= totalPages}
                    onClick={() => updateParam("page", String(page + 1))}
                  >
                    Next
                  </Button>
                </div>
              )}
            </>
          )}
        </div>
      </div>
    </div>
  );
}

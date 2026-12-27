import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { GitCompareArrows, Star, X } from "lucide-react";
import { api } from "@/api/client";
import { Button } from "@/components/ui/button";
import { useCart } from "@/context/CartContext";
import { useCompare } from "@/context/CompareContext";
import { formatINR } from "@/lib/utils";
import type { ProductDetail } from "@/types";

export function ComparePage() {
  const { items, removeCompare, clearCompare } = useCompare();
  const { addToCart } = useCart();

  const slugs = items.map((i) => i.slug).join(",");
  const { data: details = [] } = useQuery({
    queryKey: ["compare", slugs],
    queryFn: async () => (await api.get<ProductDetail[]>("/products/compare/", { params: { slugs } })).data,
    enabled: items.length > 0,
  });

  if (items.length === 0) {
    return (
      <div className="container py-20 text-center max-w-md space-y-4">
        <GitCompareArrows className="h-10 w-10 mx-auto text-[#8E8A82]" />
        <h1 className="text-2xl font-semibold">No products to compare</h1>
        <p className="text-sm text-[#6B6862]">Click the compare icon on any product card to evaluate specs side by side.</p>
        <Button asChild>
          <Link to="/shop">Browse Products</Link>
        </Button>
      </div>
    );
  }

  const allSpecKeys = Array.from(
    new Set(details.flatMap((p) => Object.keys(p.specifications || {})))
  );

  return (
    <div className="container py-10 space-y-6">
      <div className="flex items-end justify-between">
        <div>
          <h1 className="text-3xl font-semibold tracking-tight">Compare Products</h1>
          <p className="text-sm text-[#6B6862] mt-1">Side-by-side comparison of specifications & pricing</p>
        </div>
        <Button variant="outline" size="sm" onClick={clearCompare}>
          Clear All
        </Button>
      </div>

      <div className="overflow-x-auto rounded-3xl border border-[#E5E2DC] bg-white">
        <table className="w-full min-w-[680px] text-sm">
          <thead>
            <tr className="border-b border-[#E5E2DC]">
              <th className="p-5 text-left text-xs font-semibold uppercase tracking-wider text-[#6B6862] w-44">
                Feature
              </th>
              {details.map((p) => (
                <th key={p.id} className="p-5 text-left align-top">
                  <div className="relative">
                    <button
                      onClick={() => removeCompare(p.slug)}
                      className="absolute right-0 top-0 p-1 rounded-full hover:bg-[#F5F4F0]"
                    >
                      <X className="h-4 w-4" />
                    </button>
                    <Link to={`/products/${p.slug}`} className="block w-32 h-32 rounded-2xl overflow-hidden bg-[#F5F4F0] mb-3">
                      <img src={p.primary_image} alt={p.name} className="h-full w-full object-cover" />
                    </Link>
                    <Link to={`/products/${p.slug}`} className="font-semibold text-[#141413] hover:underline block pr-6">
                      {p.name}
                    </Link>
                    <Button
                      size="sm"
                      className="mt-3"
                      disabled={!p.default_variant_id}
                      onClick={() => p.default_variant_id && addToCart(p.default_variant_id, 1, true)}
                    >
                      Add to Bag
                    </Button>
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-[#F0EEE9]">
            <tr>
              <td className="p-4 font-medium text-[#6B6862]">Price</td>
              {details.map((p) => (
                <td key={p.id} className="p-4 font-semibold">{formatINR(p.base_price)}</td>
              ))}
            </tr>
            <tr>
              <td className="p-4 font-medium text-[#6B6862]">Brand</td>
              {details.map((p) => (
                <td key={p.id} className="p-4">{p.brand}</td>
              ))}
            </tr>
            <tr>
              <td className="p-4 font-medium text-[#6B6862]">Rating</td>
              {details.map((p) => (
                <td key={p.id} className="p-4">
                  <span className="inline-flex items-center gap-1 font-medium">
                    <Star className="h-3.5 w-3.5 fill-amber-500 text-amber-500" />
                    {Number(p.average_rating).toFixed(1)} ({p.review_count})
                  </span>
                </td>
              ))}
            </tr>
            <tr>
              <td className="p-4 font-medium text-[#6B6862]">GST Rate</td>
              {details.map((p) => (
                <td key={p.id} className="p-4">{Number(p.tax_rate).toFixed(0)}%</td>
              ))}
            </tr>
            {allSpecKeys.map((key) => (
              <tr key={key}>
                <td className="p-4 font-medium text-[#6B6862]">{key}</td>
                {details.map((p) => (
                  <td key={p.id} className="p-4">{p.specifications?.[key] || "—"}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

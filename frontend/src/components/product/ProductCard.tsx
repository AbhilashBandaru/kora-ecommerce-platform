import { Link } from "react-router-dom";
import { motion } from "framer-motion";
import { GitCompareArrows, Heart, Plus, Star } from "lucide-react";
import { toast } from "sonner";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";
import { useCompare } from "@/context/CompareContext";
import { api } from "@/api/client";
import { formatINR } from "@/lib/utils";
import type { ProductListItem } from "@/types";

export function ProductCard({
  product,
  index = 0,
}: {
  product: ProductListItem;
  index?: number;
}) {
  const { addToCart } = useCart();
  const { isAuthenticated } = useAuth();
  const { toggleCompare, isComparing } = useCompare();

  const handleQuickAdd = async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!product.default_variant_id) return;
    await addToCart(product.default_variant_id, 1, true);
  };

  const handleWishlist = async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (!isAuthenticated) {
      toast.info("Sign in to save items to your wishlist.");
      return;
    }
    try {
      await api.post("/wishlist/", { product_id: product.id });
      toast.success("Saved to wishlist");
    } catch {
      toast.error("Could not update wishlist");
    }
  };

  const handleCompare = (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();
    toggleCompare(product);
  };

  return (
    <motion.div
      initial={{ opacity: 0, y: 14 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-40px" }}
      transition={{ duration: 0.4, delay: Math.min(index * 0.04, 0.24) }}
      className="group flex flex-col"
    >
      <Link
        to={`/products/${product.slug}`}
        className="relative block aspect-[4/5] w-full overflow-hidden rounded-2xl bg-[#F2F0EB] border border-[#ECE9E3]"
      >
        <img
          src={product.primary_image}
          alt={product.name}
          loading="lazy"
          className="h-full w-full object-cover transition-transform duration-700 ease-out group-hover:scale-[1.04]"
        />

        {/* Badges */}
        <div className="absolute left-3 top-3 flex flex-col gap-1.5">
          {product.discount_percentage > 0 && (
            <span className="rounded-full bg-[#141413] px-2.5 py-0.5 text-[10px] font-semibold tracking-wider text-white uppercase">
              -{product.discount_percentage}%
            </span>
          )}
          {product.is_new_arrival && (
            <span className="rounded-full bg-white/90 backdrop-blur px-2.5 py-0.5 text-[10px] font-semibold tracking-wider text-[#141413] uppercase">
              New
            </span>
          )}
          {!product.in_stock && (
            <span className="rounded-full bg-rose-600 px-2.5 py-0.5 text-[10px] font-semibold tracking-wider text-white uppercase">
              Sold Out
            </span>
          )}
        </div>

        {/* Action Pills */}
        <div className="absolute right-3 top-3 flex flex-col gap-1.5 opacity-90 sm:opacity-0 sm:group-hover:opacity-100 transition-opacity duration-200">
          <button
            onClick={handleWishlist}
            aria-label="Add to wishlist"
            className="flex h-8 w-8 items-center justify-center rounded-full bg-white/95 text-[#141413] shadow-sm hover:bg-[#141413] hover:text-white transition-colors"
          >
            <Heart className="h-3.5 w-3.5" />
          </button>
          <button
            onClick={handleCompare}
            aria-label="Compare product"
            className={`flex h-8 w-8 items-center justify-center rounded-full shadow-sm transition-colors ${
              isComparing(product.slug)
                ? "bg-[#B45309] text-white"
                : "bg-white/95 text-[#141413] hover:bg-[#141413] hover:text-white"
            }`}
          >
            <GitCompareArrows className="h-3.5 w-3.5" />
          </button>
        </div>

        {/* Quick Add */}
        {product.in_stock && product.default_variant_id && (
          <button
            onClick={handleQuickAdd}
            className="absolute bottom-3 left-3 right-3 flex items-center justify-center gap-1.5 rounded-full bg-white/95 backdrop-blur-md py-2.5 text-xs font-semibold text-[#141413] shadow-md translate-y-2 opacity-0 group-hover:translate-y-0 group-hover:opacity-100 transition-all duration-250 hover:bg-[#141413] hover:text-white"
          >
            <Plus className="h-3.5 w-3.5" /> Quick Add to Bag
          </button>
        )}
      </Link>

      <div className="pt-3.5 flex flex-col flex-1">
        <div className="flex items-center justify-between gap-2 text-[11px] text-[#78746C]">
          <span className="uppercase tracking-[0.08em]">{product.category_name}</span>
          {product.review_count > 0 && (
            <span className="inline-flex items-center gap-1 font-medium text-[#141413]">
              <Star className="h-3 w-3 fill-amber-500 text-amber-500" />
              {Number(product.average_rating).toFixed(1)}
            </span>
          )}
        </div>

        <Link
          to={`/products/${product.slug}`}
          className="mt-1 text-[14.5px] font-semibold text-[#141413] leading-snug line-clamp-1 group-hover:underline"
        >
          {product.name}
        </Link>

        <div className="mt-1.5 flex items-baseline gap-2">
          <span className="text-[15px] font-semibold text-[#141413] tabular-nums">
            {formatINR(product.base_price)}
          </span>
          {product.compare_at_price && Number(product.compare_at_price) > Number(product.base_price) && (
            <span className="text-xs text-[#9C988F] line-through tabular-nums">
              {formatINR(product.compare_at_price)}
            </span>
          )}
        </div>

        {product.color_swatches?.length > 1 && (
          <div className="mt-2.5 flex items-center gap-1.5">
            {product.color_swatches.map((sw) => (
              <span
                key={sw.hex}
                title={sw.color}
                className="h-3.5 w-3.5 rounded-full border border-black/15 shadow-inner"
                style={{ backgroundColor: sw.hex }}
              />
            ))}
          </div>
        )}
      </div>
    </motion.div>
  );
}

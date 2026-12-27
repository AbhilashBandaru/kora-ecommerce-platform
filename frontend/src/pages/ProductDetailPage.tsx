import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Check,
  ChevronRight,
  GitCompareArrows,
  Heart,
  Minus,
  Plus,
  RotateCcw,
  ShieldCheck,
  Star,
  Truck,
} from "lucide-react";
import { toast } from "sonner";
import { api } from "@/api/client";
import { ProductCard } from "@/components/product/ProductCard";
import { Button } from "@/components/ui/button";
import { Badge, Input, Textarea } from "@/components/ui/primitives";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";
import { useCompare } from "@/context/CompareContext";
import { formatDate, formatINR, getErrorMessage } from "@/lib/utils";
import type { ProductDetail, ProductListItem, ProductVariant } from "@/types";

export function ProductDetailPage() {
  const { slug } = useParams();
  const queryClient = useQueryClient();
  const { addToCart } = useCart();
  const { isAuthenticated } = useAuth();
  const { recordRecentlyViewed, toggleCompare, isComparing } = useCompare();

  const [selectedVariant, setSelectedVariant] = useState<ProductVariant | null>(null);
  const [selectedImage, setSelectedImage] = useState<string>("");
  const [qty, setQty] = useState(1);

  const [rating, setRating] = useState(5);
  const [reviewTitle, setReviewTitle] = useState("");
  const [reviewComment, setReviewComment] = useState("");
  const [submittingReview, setSubmittingReview] = useState(false);

  const { data: product, isLoading, isError } = useQuery({
    queryKey: ["product", slug],
    queryFn: async () => (await api.get<ProductDetail>(`/products/${slug}/`)).data,
    enabled: Boolean(slug),
  });

  const { data: related = [] } = useQuery({
    queryKey: ["product", slug, "related"],
    queryFn: async () => (await api.get<ProductListItem[]>(`/products/${slug}/related/`)).data,
    enabled: Boolean(slug),
  });

  useEffect(() => {
    if (product) {
      const def = product.variants.find((v) => v.is_default) || product.variants[0] || null;
      setSelectedVariant(def);
      setSelectedImage(product.images?.[0]?.url || product.primary_image);
      setQty(1);
      recordRecentlyViewed(product);
      if (isAuthenticated) {
        api.post("/recently-viewed/", { product_id: product.id }).catch(() => {});
      }
    }
  }, [product?.id]);

  const handleSubmitReview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!product) return;
    setSubmittingReview(true);
    try {
      await api.post(`/products/${product.slug}/reviews/`, {
        rating,
        title: reviewTitle,
        comment: reviewComment,
      });
      toast.success("Thank you for your review!");
      setReviewTitle("");
      setReviewComment("");
      queryClient.invalidateQueries({ queryKey: ["product", slug] });
    } catch (err) {
      toast.error(getErrorMessage(err));
    } finally {
      setSubmittingReview(false);
    }
  };

  if (isLoading) {
    return (
      <div className="container py-12 grid grid-cols-1 lg:grid-cols-2 gap-12 animate-pulse">
        <div className="aspect-[4/5] rounded-3xl bg-[#ECE9E3]" />
        <div className="space-y-4">
          <div className="h-6 w-1/3 rounded bg-[#ECE9E3]" />
          <div className="h-10 w-3/4 rounded bg-[#ECE9E3]" />
          <div className="h-8 w-1/4 rounded bg-[#ECE9E3]" />
          <div className="h-32 w-full rounded bg-[#ECE9E3]" />
        </div>
      </div>
    );
  }

  if (isError || !product) {
    return (
      <div className="container py-20 text-center">
        <h1 className="text-2xl font-semibold">Product not found</h1>
        <Button asChild className="mt-6">
          <Link to="/shop">Back to Shop</Link>
        </Button>
      </div>
    );
  }

  const gallery = product.images?.length
    ? product.images.map((i) => i.url)
    : [product.primary_image].filter(Boolean);
  const price = selectedVariant ? selectedVariant.price : product.base_price;
  const compareAt = selectedVariant?.compare_at_price || product.compare_at_price;
  const inStock = selectedVariant ? selectedVariant.is_in_stock : product.in_stock;
  const maxQty = selectedVariant ? Math.max(1, selectedVariant.quantity_available) : 1;

  return (
    <div className="container py-8 space-y-20">
      {/* Breadcrumbs */}
      <nav className="flex items-center gap-2 text-xs text-[#6B6862]">
        <Link to="/" className="hover:text-[#141413]">Home</Link>
        <ChevronRight className="h-3.5 w-3.5" />
        <Link to="/shop" className="hover:text-[#141413]">Shop</Link>
        <ChevronRight className="h-3.5 w-3.5" />
        <Link to={`/shop?category=${product.category_slug}`} className="hover:text-[#141413]">
          {product.category_name}
        </Link>
        <ChevronRight className="h-3.5 w-3.5" />
        <span className="text-[#141413] font-medium truncate">{product.name}</span>
      </nav>

      {/* Main PDP */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-14">
        {/* Gallery */}
        <div className="lg:col-span-7 space-y-4">
          <div className="aspect-[4/4.2] overflow-hidden rounded-3xl border border-[#E5E2DC] bg-[#F2F0EB]">
            <img
              src={selectedImage || product.primary_image}
              alt={product.name}
              className="h-full w-full object-cover"
            />
          </div>
          {gallery.length > 1 && (
            <div className="flex gap-3 overflow-x-auto pb-1">
              {gallery.map((imgUrl, idx) => (
                <button
                  key={idx}
                  onClick={() => setSelectedImage(imgUrl)}
                  className={`h-20 w-20 shrink-0 overflow-hidden rounded-2xl border-2 transition-all ${
                    selectedImage === imgUrl ? "border-[#141413]" : "border-transparent opacity-70 hover:opacity-100"
                  }`}
                >
                  <img src={imgUrl} alt="" className="h-full w-full object-cover" />
                </button>
              ))}
            </div>
          )}
        </div>

        {/* Details */}
        <div className="lg:col-span-5 space-y-6">
          <div>
            <div className="flex items-center gap-2 mb-2">
              <Badge>{product.brand}</Badge>
              {product.is_bestseller && (
                <span className="rounded-full bg-amber-100 text-amber-900 px-2.5 py-0.5 text-[11px] font-semibold">
                  Bestseller
                </span>
              )}
            </div>
            <h1 className="text-3xl sm:text-4xl font-semibold tracking-tight text-[#141413]">
              {product.name}
            </h1>
            <div className="mt-3 flex items-center gap-3 text-sm">
              <span className="inline-flex items-center gap-1 font-semibold">
                <Star className="h-4 w-4 fill-amber-500 text-amber-500" />
                {Number(product.average_rating).toFixed(1)}
              </span>
              <a href="#reviews" className="text-[#6B6862] hover:underline">
                ({product.review_count} verified review{product.review_count === 1 ? "" : "s"})
              </a>
              <span className="text-[#D4D0C8]">|</span>
              <span className="font-mono text-xs text-[#6B6862]">
                SKU: {selectedVariant?.sku || product.sku_prefix}
              </span>
            </div>
          </div>

          <div className="flex items-baseline gap-3 pb-5 border-b border-[#E5E2DC]">
            <span className="text-3xl font-semibold tabular-nums">{formatINR(price)}</span>
            {compareAt && Number(compareAt) > Number(price) && (
              <>
                <span className="text-lg text-[#9C988F] line-through tabular-nums">
                  {formatINR(compareAt)}
                </span>
                <span className="rounded-full bg-emerald-50 border border-emerald-200 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
                  Save {formatINR(Number(compareAt) - Number(price))}
                </span>
              </>
            )}
            <span className="text-xs text-[#78746C] ml-auto">
              +{Number(product.tax_rate).toFixed(0)}% GST
            </span>
          </div>

          <p className="text-[15px] text-[#4F4C46] leading-relaxed">{product.short_description}</p>

          {/* Variant Selector */}
          {product.variants.length > 0 && (
            <div className="space-y-3">
              <p className="text-xs font-semibold uppercase tracking-wider text-[#6B6862]">
                Edition / Finish:{" "}
                <span className="text-[#141413] normal-case">{selectedVariant?.name}</span>
              </p>
              <div className="flex flex-wrap gap-2.5">
                {product.variants.map((v) => {
                  const active = selectedVariant?.id === v.id;
                  return (
                    <button
                      key={v.id}
                      onClick={() => {
                        setSelectedVariant(v);
                        setQty(1);
                        if (v.image_url) setSelectedImage(v.image_url);
                      }}
                      className={`inline-flex items-center gap-2 rounded-full border px-4 py-2 text-xs font-medium transition-all ${
                        active
                          ? "border-[#141413] bg-[#141413] text-white"
                          : "border-[#DFDCD5] bg-white hover:border-[#141413]"
                      } ${!v.is_in_stock ? "opacity-50" : ""}`}
                    >
                      {v.color_hex && (
                        <span
                          className="h-3 w-3 rounded-full border border-white/40"
                          style={{ backgroundColor: v.color_hex }}
                        />
                      )}
                      {v.name}
                    </button>
                  );
                })}
              </div>
              {selectedVariant && (
                <p className="text-xs font-medium">
                  {selectedVariant.is_in_stock ? (
                    selectedVariant.is_low_stock ? (
                      <span className="text-amber-700">
                        Only {selectedVariant.quantity_available} left — order soon
                      </span>
                    ) : (
                      <span className="text-[#065F46] inline-flex items-center gap-1">
                        <Check className="h-3.5 w-3.5" /> In stock ({selectedVariant.quantity_available} ready to ship)
                      </span>
                    )
                  ) : (
                    <span className="text-rose-600">Currently out of stock</span>
                  )}
                </p>
              )}
            </div>
          )}

          {/* Qty & Add to bag */}
          <div className="flex flex-wrap items-center gap-3 pt-2">
            <div className="inline-flex h-12 items-center rounded-full border border-[#DFDCD5] bg-white px-1">
              <button
                onClick={() => setQty((q) => Math.max(1, q - 1))}
                className="p-2.5 rounded-full hover:bg-[#F5F4F0]"
                aria-label="Decrease quantity"
              >
                <Minus className="h-4 w-4" />
              </button>
              <span className="w-10 text-center text-sm font-semibold tabular-nums">{qty}</span>
              <button
                onClick={() => setQty((q) => Math.min(maxQty, Math.min(20, q + 1)))}
                className="p-2.5 rounded-full hover:bg-[#F5F4F0]"
                aria-label="Increase quantity"
              >
                <Plus className="h-4 w-4" />
              </button>
            </div>

            <Button
              size="lg"
              className="flex-1 min-w-[180px]"
              disabled={!inStock || !selectedVariant}
              onClick={() => selectedVariant && addToCart(selectedVariant.id, qty, true)}
            >
              {inStock ? "Add to Bag" : "Out of Stock"}
            </Button>

            <Button
              size="icon"
              variant="outline"
              aria-label="Save to wishlist"
              onClick={async () => {
                if (!isAuthenticated) {
                  toast.info("Sign in to save to your wishlist.");
                  return;
                }
                await api.post("/wishlist/", { product_id: product.id, variant_id: selectedVariant?.id });
                toast.success("Added to wishlist");
              }}
              className="h-12 w-12"
            >
              <Heart className="h-4 w-4" />
            </Button>
            <Button
              size="icon"
              variant={isComparing(product.slug) ? "accent" : "outline"}
              aria-label="Compare product"
              onClick={() => toggleCompare(product)}
              className="h-12 w-12"
            >
              <GitCompareArrows className="h-4 w-4" />
            </Button>
          </div>

          <div className="grid grid-cols-3 gap-3 pt-4 border-t border-[#E5E2DC] text-[11px] text-[#5A5751]">
            <div className="flex flex-col items-center text-center gap-1.5 rounded-2xl bg-[#F5F4F0] p-3">
              <Truck className="h-4 w-4 text-[#141413]" /> Free above ₹2,999
            </div>
            <div className="flex flex-col items-center text-center gap-1.5 rounded-2xl bg-[#F5F4F0] p-3">
              <RotateCcw className="h-4 w-4 text-[#141413]" /> 14-Day Returns
            </div>
            <div className="flex flex-col items-center text-center gap-1.5 rounded-2xl bg-[#F5F4F0] p-3">
              <ShieldCheck className="h-4 w-4 text-[#141413]" /> GST Invoice
            </div>
          </div>

          {/* Highlights */}
          {product.highlights?.length > 0 && (
            <div className="pt-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#141413] mb-3">
                Key Highlights
              </h3>
              <ul className="space-y-2 text-sm text-[#4F4C46]">
                {product.highlights.map((h) => (
                  <li key={h} className="flex items-start gap-2.5">
                    <Check className="h-4 w-4 text-[#065F46] shrink-0 mt-0.5" />
                    <span>{h}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>

      {/* Story & Specifications */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 pt-10 border-t border-[#E5E2DC]">
        <div className="lg:col-span-7 space-y-4">
          <h2 className="text-2xl font-semibold tracking-tight">About the Design</h2>
          <p className="text-[15px] leading-relaxed text-[#4F4C46]">{product.description}</p>
        </div>
        {Object.keys(product.specifications || {}).length > 0 && (
          <div className="lg:col-span-5">
            <h2 className="text-lg font-semibold tracking-tight mb-4">Technical Specifications</h2>
            <div className="rounded-2xl border border-[#E5E2DC] bg-white divide-y divide-[#F0EEE9]">
              {Object.entries(product.specifications).map(([k, v]) => (
                <div key={k} className="flex justify-between gap-4 px-5 py-3 text-sm">
                  <span className="text-[#6B6862]">{k}</span>
                  <span className="font-medium text-[#141413] text-right">{v}</span>
                </div>
              ))}
              <div className="flex justify-between gap-4 px-5 py-3 text-sm">
                <span className="text-[#6B6862]">HSN Code</span>
                <span className="font-mono text-xs text-[#141413]">{product.hsn_code}</span>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Reviews */}
      <section id="reviews" className="pt-10 border-t border-[#E5E2DC] space-y-8">
        <div className="flex flex-wrap items-end justify-between gap-4">
          <div>
            <h2 className="text-2xl font-semibold tracking-tight">Customer Reviews</h2>
            <p className="text-sm text-[#6B6862] mt-1">
              {Number(product.average_rating).toFixed(1)} out of 5 based on {product.review_count} review{product.review_count === 1 ? "" : "s"}
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
          <div className="lg:col-span-7 space-y-4">
            {product.reviews.length === 0 ? (
              <div className="rounded-2xl border border-[#E5E2DC] bg-white p-8 text-center text-sm text-[#6B6862]">
                No reviews yet. Be the first to share your experience!
              </div>
            ) : (
              product.reviews.map((rev) => (
                <div key={rev.id} className="rounded-2xl border border-[#E5E2DC] bg-white p-6">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-1">
                      {Array.from({ length: 5 }).map((_, i) => (
                        <Star
                          key={i}
                          className={`h-3.5 w-3.5 ${
                            i < rev.rating ? "fill-amber-500 text-amber-500" : "text-[#DFDCD5]"
                          }`}
                        />
                      ))}
                    </div>
                    <span className="text-xs text-[#8E8A82]">{formatDate(rev.created_at)}</span>
                  </div>
                  <h4 className="font-semibold text-[#141413] mt-2">{rev.title}</h4>
                  <p className="text-sm text-[#4F4C46] mt-1.5 leading-relaxed">{rev.comment}</p>
                  <div className="mt-3 flex items-center gap-2 text-xs text-[#6B6862]">
                    <span className="font-medium text-[#141413]">{rev.user_name}</span>
                    {rev.is_verified_purchase && (
                      <span className="rounded-full bg-emerald-50 text-emerald-700 px-2 py-0.5 text-[10px] font-semibold">
                        Verified Buyer
                      </span>
                    )}
                  </div>
                </div>
              ))
            )}
          </div>

          <div className="lg:col-span-5">
            <div className="rounded-2xl border border-[#E5E2DC] bg-white p-6">
              <h3 className="text-base font-semibold mb-4">Write a Review</h3>
              {isAuthenticated ? (
                <form onSubmit={handleSubmitReview} className="space-y-4">
                  <div className="flex items-center gap-1.5">
                    {[1, 2, 3, 4, 5].map((star) => (
                      <button
                        key={star}
                        type="button"
                        onClick={() => setRating(star)}
                        className="p-0.5"
                      >
                        <Star
                          className={`h-6 w-6 transition-colors ${
                            star <= rating ? "fill-amber-500 text-amber-500" : "text-[#DFDCD5]"
                          }`}
                        />
                      </button>
                    ))}
                  </div>
                  <Input
                    required
                    placeholder="Review headline"
                    value={reviewTitle}
                    onChange={(e) => setReviewTitle(e.target.value)}
                  />
                  <Textarea
                    required
                    placeholder="Share what stood out about the build, finish, or daily use..."
                    value={reviewComment}
                    onChange={(e) => setReviewComment(e.target.value)}
                  />
                  <Button type="submit" disabled={submittingReview} className="w-full">
                    {submittingReview ? "Posting..." : "Submit Review"}
                  </Button>
                </form>
              ) : (
                <div className="text-sm text-[#6B6862] space-y-3">
                  <p>Sign in to share your verified review for this product.</p>
                  <Button asChild variant="outline" size="sm">
                    <Link to="/login">Sign in</Link>
                  </Button>
                </div>
              )}
            </div>
          </div>
        </div>
      </section>

      {/* Related Products */}
      {related.length > 0 && (
        <section className="pt-10 border-t border-[#E5E2DC]">
          <h2 className="text-2xl font-semibold tracking-tight mb-6">You Might Also Like</h2>
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-x-5 gap-y-8">
            {related.map((p, idx) => (
              <ProductCard key={p.id} product={p} index={idx} />
            ))}
          </div>
        </section>
      )}
    </div>
  );
}

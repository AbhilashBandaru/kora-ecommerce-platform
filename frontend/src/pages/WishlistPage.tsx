import { Link } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Heart, ShoppingBag, Trash2 } from "lucide-react";
import { toast } from "sonner";
import { api } from "@/api/client";
import { Button } from "@/components/ui/button";
import { useAuth } from "@/context/AuthContext";
import { useCart } from "@/context/CartContext";
import { formatINR } from "@/lib/utils";
import type { WishlistItem } from "@/types";

export function WishlistPage() {
  const { isAuthenticated } = useAuth();
  const { addToCart } = useCart();
  const queryClient = useQueryClient();

  const { data: items = [], isLoading } = useQuery({
    queryKey: ["wishlist"],
    queryFn: async () => (await api.get<WishlistItem[]>("/wishlist/")).data,
    enabled: isAuthenticated,
  });

  if (!isAuthenticated) {
    return (
      <div className="container py-20 text-center max-w-md space-y-4">
        <Heart className="h-10 w-10 mx-auto text-[#8E8A82]" />
        <h1 className="text-2xl font-semibold">Sign in to view your wishlist</h1>
        <p className="text-sm text-[#6B6862]">Save your favorite products and revisit them across devices.</p>
        <Button asChild size="lg">
          <Link to="/login?next=/wishlist">Sign in</Link>
        </Button>
      </div>
    );
  }

  return (
    <div className="container py-10 space-y-8">
      <div>
        <h1 className="text-3xl font-semibold tracking-tight">Saved Wishlist</h1>
        <p className="text-sm text-[#6B6862] mt-1">{items.length} saved item(s)</p>
      </div>

      {isLoading ? (
        <p className="text-sm text-[#6B6862]">Loading wishlist...</p>
      ) : items.length === 0 ? (
        <div className="rounded-3xl border border-[#E5E2DC] bg-white p-14 text-center space-y-4">
          <Heart className="h-10 w-10 mx-auto text-[#B5B0A8]" />
          <p className="font-semibold text-lg">Your wishlist is empty</p>
          <Button asChild>
            <Link to="/shop">Explore Products</Link>
          </Button>
        </div>
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
          {items.map((w) => (
            <div key={w.id} className="rounded-2xl border border-[#E5E2DC] bg-white overflow-hidden flex flex-col">
              <Link to={`/products/${w.product.slug}`} className="aspect-[4/4.5] bg-[#F2F0EB] overflow-hidden">
                <img src={w.product.primary_image} alt={w.product.name} className="h-full w-full object-cover" />
              </Link>
              <div className="p-4 flex-1 flex flex-col justify-between gap-3">
                <div>
                  <Link to={`/products/${w.product.slug}`} className="font-semibold text-sm line-clamp-1 hover:underline">
                    {w.product.name}
                  </Link>
                  <p className="text-sm font-semibold mt-1">{formatINR(w.product.base_price)}</p>
                </div>
                <div className="flex gap-2">
                  <Button
                    size="sm"
                    className="flex-1"
                    disabled={!w.product.default_variant_id}
                    onClick={() => w.product.default_variant_id && addToCart(w.product.default_variant_id, 1, true)}
                  >
                    <ShoppingBag className="h-3.5 w-3.5" /> Add
                  </Button>
                  <Button
                    size="icon"
                    variant="outline"
                    className="h-9 w-9 text-rose-600"
                    onClick={async () => {
                      await api.delete(`/wishlist/${w.id}/`);
                      queryClient.invalidateQueries({ queryKey: ["wishlist"] });
                      toast.info("Removed from wishlist");
                    }}
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </Button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

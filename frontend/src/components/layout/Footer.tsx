import { Link } from "react-router-dom";
import { ShieldCheck, Truck, RotateCcw, Headphones } from "lucide-react";

export function Footer() {
  return (
    <footer className="bg-[#141413] text-[#E7E3DC] mt-20">
      <div className="border-b border-white/10">
        <div className="container py-10 grid grid-cols-2 lg:grid-cols-4 gap-6">
          {[
            { icon: Truck, title: "Complimentary Shipping", desc: "Free delivery on orders above ₹2,999" },
            { icon: RotateCcw, title: "14-Day Easy Returns", desc: "Hassle-free doorstep pickup & refunds" },
            { icon: ShieldCheck, title: "Verified Secure Payments", desc: "Razorpay encrypted UPI, Cards & COD" },
            { icon: Headphones, title: "Dedicated Support", desc: "Mon–Sat, 9 AM to 7 PM IST" },
          ].map(({ icon: Icon, title, desc }) => (
            <div key={title} className="flex items-start gap-3">
              <div className="rounded-full bg-white/10 p-2.5 text-amber-300">
                <Icon className="h-4 w-4" />
              </div>
              <div>
                <p className="text-sm font-semibold text-white">{title}</p>
                <p className="text-xs text-[#A8A39A] mt-0.5">{desc}</p>
              </div>
            </div>
          ))}
        </div>
      </div>

      <div className="container py-14 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-10">
        <div>
          <div className="flex items-center gap-2 mb-4">
            <span className="inline-flex h-8 w-8 items-center justify-center rounded-full bg-white text-[#141413] font-serif text-lg">
              K
            </span>
            <span className="text-lg font-semibold tracking-[0.2em] text-white">KORA</span>
          </div>
          <p className="text-sm text-[#A8A39A] leading-relaxed max-w-xs">
            Thoughtfully engineered audio, workspace hardware, and calm everyday objects designed to endure.
          </p>
        </div>

        <div>
          <h4 className="text-xs font-semibold uppercase tracking-[0.14em] text-white mb-4">Shop</h4>
          <ul className="space-y-2.5 text-sm text-[#A8A39A]">
            <li><Link to="/shop" className="hover:text-white transition-colors">All Products</Link></li>
            <li><Link to="/shop?category=audio" className="hover:text-white transition-colors">Audio</Link></li>
            <li><Link to="/shop?category=workspace" className="hover:text-white transition-colors">Workspace</Link></li>
            <li><Link to="/shop?category=carry" className="hover:text-white transition-colors">Carry Goods</Link></li>
            <li><Link to="/shop?category=lighting" className="hover:text-white transition-colors">Lighting</Link></li>
          </ul>
        </div>

        <div>
          <h4 className="text-xs font-semibold uppercase tracking-[0.14em] text-white mb-4">Customer Care</h4>
          <ul className="space-y-2.5 text-sm text-[#A8A39A]">
            <li><Link to="/account/orders" className="hover:text-white transition-colors">Track Your Order</Link></li>
            <li><Link to="/wishlist" className="hover:text-white transition-colors">Saved Wishlist</Link></li>
            <li><Link to="/compare" className="hover:text-white transition-colors">Compare Products</Link></li>
            <li><Link to="/account/addresses" className="hover:text-white transition-colors">Manage Addresses</Link></li>
          </ul>
        </div>

        <div>
          <h4 className="text-xs font-semibold uppercase tracking-[0.14em] text-white mb-4">Policies</h4>
          <ul className="space-y-2.5 text-sm text-[#A8A39A]">
            <li><Link to="/privacy-policy" className="hover:text-white transition-colors">Privacy Policy</Link></li>
            <li><Link to="/terms" className="hover:text-white transition-colors">Terms & Conditions</Link></li>
            <li><Link to="/return-policy" className="hover:text-white transition-colors">Return & Refund Policy</Link></li>
          </ul>
          <p className="text-xs text-[#7F7A72] mt-5">
            Bengaluru, India · support@kora.example.com
          </p>
        </div>
      </div>

      <div className="border-t border-white/10">
        <div className="container py-5 flex flex-col sm:flex-row items-center justify-between gap-2 text-xs text-[#8C877E]">
          <p>© {new Date().getFullYear()} KORA Living. Demonstration e-commerce application.</p>
          <p>GST-Ready · Razorpay Test Mode Enabled</p>
        </div>
      </div>
    </footer>
  );
}

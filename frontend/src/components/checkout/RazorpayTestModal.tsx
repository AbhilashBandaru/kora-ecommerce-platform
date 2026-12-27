import { useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { Building2, CreditCard, Lock, ShieldCheck, Smartphone, XCircle } from "lucide-react";
import { formatINR } from "@/lib/utils";
import { Button } from "@/components/ui/button";

interface RazorpayTestModalProps {
  open: boolean;
  orderNumber: string;
  razorpayOrderId: string;
  amountPaise: number;
  customerEmail: string;
  isSimulated: boolean;
  onSimulateOutcome: (outcome: "success" | "fail", method: string) => Promise<void>;
  onCancel: () => void;
}

export function RazorpayTestModal({
  open,
  orderNumber,
  razorpayOrderId,
  amountPaise,
  customerEmail,
  isSimulated,
  onSimulateOutcome,
  onCancel,
}: RazorpayTestModalProps) {
  const [method, setMethod] = useState<"upi" | "card" | "netbanking">("upi");
  const [busy, setBusy] = useState(false);

  const amountINR = amountPaise / 100;

  const trigger = async (outcome: "success" | "fail") => {
    setBusy(true);
    try {
      await onSimulateOutcome(outcome, method);
    } finally {
      setBusy(false);
    }
  };

  return (
    <AnimatePresence>
      {open && (
        <motion.div
          initial={{ opacity: 0 }}
          animate={{ opacity: 1 }}
          exit={{ opacity: 0 }}
          className="fixed inset-0 z-50 bg-black/60 backdrop-blur-sm flex items-center justify-center p-4"
        >
          <motion.div
            initial={{ opacity: 0, scale: 0.95, y: 12 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.95, y: 12 }}
            className="w-full max-w-md rounded-3xl overflow-hidden bg-white shadow-2xl border border-[#E5E2DC]"
          >
            <div className="bg-[#0C2340] text-white px-6 py-5 flex items-center justify-between">
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-semibold tracking-wider text-sm">KORA</span>
                  <span className="rounded-full bg-amber-400/20 text-amber-300 border border-amber-400/40 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wide">
                    Razorpay Test Mode
                  </span>
                </div>
                <p className="text-xs text-slate-300 mt-1 font-mono">{orderNumber}</p>
              </div>
              <div className="text-right">
                <p className="text-[11px] text-slate-300">Payable Amount</p>
                <p className="text-xl font-bold tabular-nums">{formatINR(amountINR, 2)}</p>
              </div>
            </div>

            <div className="p-6 space-y-5">
              {isSimulated && (
                <div className="rounded-2xl bg-amber-50 border border-amber-200 px-4 py-3 text-xs text-amber-900 leading-relaxed">
                  <strong>Sandbox Simulator Active:</strong> Placeholder Razorpay test keys detected. No real card or bank data is collected and no real money is charged. The payment still completes server-side HMAC-SHA256 signature verification.
                </div>
              )}

              <div>
                <p className="text-xs font-semibold uppercase tracking-wider text-[#6B6862] mb-2.5">
                  Choose Test Payment Method
                </p>
                <div className="grid grid-cols-3 gap-2">
                  {[
                    { id: "upi" as const, label: "UPI", icon: Smartphone },
                    { id: "card" as const, label: "Card", icon: CreditCard },
                    { id: "netbanking" as const, label: "NetBanking", icon: Building2 },
                  ].map(({ id, label, icon: Icon }) => (
                    <button
                      key={id}
                      type="button"
                      onClick={() => setMethod(id)}
                      className={`flex flex-col items-center gap-1.5 rounded-2xl border py-3 text-xs font-medium transition-all ${
                        method === id
                          ? "border-[#0C2340] bg-[#F0F4F8] text-[#0C2340]"
                          : "border-[#E5E2DC] hover:border-[#B5B0A8]"
                      }`}
                    >
                      <Icon className="h-4 w-4" />
                      {label}
                    </button>
                  ))}
                </div>
              </div>

              <div className="rounded-2xl bg-[#F5F4F0] px-4 py-3 text-xs text-[#6B6862] space-y-1">
                <div className="flex justify-between">
                  <span>Razorpay Order ID</span>
                  <span className="font-mono text-[#141413]">{razorpayOrderId}</span>
                </div>
                <div className="flex justify-between">
                  <span>Receipt Email</span>
                  <span className="text-[#141413]">{customerEmail}</span>
                </div>
              </div>

              <div className="space-y-2.5">
                <Button
                  className="w-full bg-[#0C2340] hover:bg-[#16365E]"
                  size="lg"
                  disabled={busy}
                  onClick={() => trigger("success")}
                >
                  <ShieldCheck className="h-4 w-4" />
                  {busy ? "Verifying signature..." : `Simulate Successful Payment (${formatINR(amountINR, 2)})`}
                </Button>
                <div className="grid grid-cols-2 gap-2">
                  <Button
                    variant="outline"
                    disabled={busy}
                    onClick={() => trigger("fail")}
                    className="text-rose-600 border-rose-200 hover:bg-rose-50"
                  >
                    <XCircle className="h-4 w-4" /> Simulate Failure
                  </Button>
                  <Button variant="ghost" disabled={busy} onClick={onCancel}>
                    Cancel
                  </Button>
                </div>
              </div>

              <p className="flex items-center justify-center gap-1.5 text-[11px] text-[#8E8A82]">
                <Lock className="h-3 w-3" /> Secured with server-side HMAC-SHA256 verification
              </p>
            </div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}

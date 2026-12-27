import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatINR(value: number | string | null | undefined, fractionDigits = 0): string {
  const num = Number(value ?? 0);
  if (Number.isNaN(num)) return "₹0";
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: fractionDigits,
    maximumFractionDigits: fractionDigits,
  }).format(num);
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return "—";
  return new Date(value).toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export function getStatusBadgeClass(status: string): string {
  const map: Record<string, string> = {
    delivered: "bg-emerald-50 text-emerald-700 border-emerald-200",
    paid: "bg-emerald-50 text-emerald-700 border-emerald-200",
    captured: "bg-emerald-50 text-emerald-700 border-emerald-200",
    approved: "bg-emerald-50 text-emerald-700 border-emerald-200",
    confirmed: "bg-sky-50 text-sky-700 border-sky-200",
    processing: "bg-indigo-50 text-indigo-700 border-indigo-200",
    packed: "bg-violet-50 text-violet-700 border-violet-200",
    shipped: "bg-amber-50 text-amber-800 border-amber-200",
    out_for_delivery: "bg-amber-50 text-amber-800 border-amber-200",
    pending: "bg-stone-100 text-stone-700 border-stone-200",
    pending_payment: "bg-orange-50 text-orange-700 border-orange-200",
    return_requested: "bg-orange-50 text-orange-700 border-orange-200",
    cancelled: "bg-rose-50 text-rose-700 border-rose-200",
    failed: "bg-rose-50 text-rose-700 border-rose-200",
    rejected: "bg-rose-50 text-rose-700 border-rose-200",
    refunded: "bg-purple-50 text-purple-700 border-purple-200",
    partially_refunded: "bg-purple-50 text-purple-700 border-purple-200",
  };
  return map[status] || "bg-stone-100 text-stone-700 border-stone-200";
}

export function getOrCreateCartSession(): string {
  const key = "kora_cart_session";
  let existing = localStorage.getItem(key);
  if (!existing) {
    existing = crypto.randomUUID().replace(/-/g, "");
    localStorage.setItem(key, existing);
  }
  return existing;
}

export function getErrorMessage(error: unknown, fallback = "Something went wrong. Please try again."): string {
  if (typeof error === "object" && error !== null && "response" in error) {
    const resp = (error as { response?: { data?: { message?: string; detail?: string } } }).response;
    if (resp?.data?.message) return resp.data.message;
    if (resp?.data?.detail) return resp.data.detail;
  }
  if (error instanceof Error) return error.message;
  return fallback;
}

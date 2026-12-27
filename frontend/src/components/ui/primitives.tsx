import * as React from "react";
import { cn } from "@/lib/utils";

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, type, ...props }, ref) => {
    return (
      <input
        type={type}
        className={cn(
          "flex h-11 w-full rounded-xl border border-[#DFDCD5] bg-white px-4 py-2 text-sm text-[#141413] transition-colors placeholder:text-[#8E8A82] focus-visible:border-[#141413] focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-[#141413] disabled:cursor-not-allowed disabled:opacity-50",
          className
        )}
        ref={ref}
        {...props}
      />
    );
  }
);
Input.displayName = "Input";

export const Textarea = React.forwardRef<HTMLTextAreaElement, React.TextareaHTMLAttributes<HTMLTextAreaElement>>(
  ({ className, ...props }, ref) => {
    return (
      <textarea
        className={cn(
          "flex min-h-[96px] w-full rounded-xl border border-[#DFDCD5] bg-white px-4 py-3 text-sm text-[#141413] transition-colors placeholder:text-[#8E8A82] focus-visible:border-[#141413] focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-[#141413] disabled:cursor-not-allowed disabled:opacity-50",
          className
        )}
        ref={ref}
        {...props}
      />
    );
  }
);
Textarea.displayName = "Textarea";

export const Badge = ({
  className,
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) => (
  <span
    className={cn(
      "inline-flex items-center rounded-full border border-[#E5E2DC] bg-[#F5F4F0] px-2.5 py-0.5 text-[11px] font-medium tracking-wide text-[#141413]",
      className
    )}
  >
    {children}
  </span>
);

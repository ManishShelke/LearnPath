import * as React from "react";
import { cn } from "@/lib/utils";

export const Input = React.forwardRef<HTMLInputElement, React.InputHTMLAttributes<HTMLInputElement>>(
  ({ className, ...props }, ref) => (
    <input
      ref={ref}
      className={cn(
        "flex h-11 w-full rounded-2xl border border-[#E9E7DD] bg-white px-4 text-sm text-[#15213D] placeholder:text-[#747B8B]/70 transition-colors focus:border-[#0047FF] focus:outline-none focus:ring-2 focus:ring-[#0047FF]/15 disabled:opacity-55",
        className
      )}
      {...props}
    />
  )
);
Input.displayName = "Input";

export const Textarea = React.forwardRef<
  HTMLTextAreaElement,
  React.TextareaHTMLAttributes<HTMLTextAreaElement>
>(({ className, ...props }, ref) => (
  <textarea
    ref={ref}
    className={cn(
      "flex min-h-[100px] w-full rounded-2xl border border-[#E9E7DD] bg-white p-4 text-sm text-[#15213D] placeholder:text-[#747B8B]/70 transition-colors focus:border-[#0047FF] focus:outline-none focus:ring-2 focus:ring-[#0047FF]/15 disabled:opacity-55",
      className
    )}
    {...props}
  />
));
Textarea.displayName = "Textarea";

export const Label = React.forwardRef<HTMLLabelElement, React.LabelHTMLAttributes<HTMLLabelElement>>(
  ({ className, ...props }, ref) => (
    <label
      ref={ref}
      className={cn("block text-xs font-semibold uppercase tracking-wide text-[#15213D]/80 mb-1.5", className)}
      {...props}
    />
  )
);
Label.displayName = "Label";

export const SelectField = React.forwardRef<
  HTMLSelectElement,
  React.SelectHTMLAttributes<HTMLSelectElement>
>(({ className, children, ...props }, ref) => (
  <select
    ref={ref}
    className={cn(
      "flex h-11 w-full rounded-2xl border border-[#E9E7DD] bg-white px-4 text-sm text-[#15213D] transition-colors focus:border-[#0047FF] focus:outline-none focus:ring-2 focus:ring-[#0047FF]/15 disabled:opacity-55",
      className
    )}
    {...props}
  >
    {children}
  </select>
));
SelectField.displayName = "SelectField";

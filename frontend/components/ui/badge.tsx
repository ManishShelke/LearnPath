import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const badgeVariants = cva(
  "inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-[11px] font-semibold tracking-tight whitespace-nowrap",
  {
    variants: {
      variant: {
        electric: "border-[#0047FF]/25 bg-[#EEF3FF] text-[#0047FF]",
        navy: "border-[#15213D]/15 bg-[#15213D]/5 text-[#15213D]",
        cream: "border-[#E9E7DD] bg-[#FFF8E7] text-[#15213D]",
        muted: "border-[#E9E7DD] bg-white text-[#747B8B]",
        success: "border-[#16845B]/25 bg-[#E8F5EF] text-[#16845B]",
        warning: "border-[#D99A29]/30 bg-[#FDF5E4] text-[#9A6A10]",
        danger: "border-[#D94848]/30 bg-[#FDECEC] text-[#D94848]",
        onElectric: "border-white/30 bg-white/15 text-white",
      },
    },
    defaultVariants: {
      variant: "muted",
    },
  }
);

export interface BadgeProps
  extends React.HTMLAttributes<HTMLSpanElement>,
    VariantProps<typeof badgeVariants> {}

export function Badge({ className, variant, ...props }: BadgeProps) {
  return <span className={cn(badgeVariants({ variant }), className)} {...props} />;
}

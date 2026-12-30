import * as React from "react";
import { cva, type VariantProps } from "class-variance-authority";
import { cn } from "@/lib/utils";

const buttonVariants = cva(
  "inline-flex items-center justify-center gap-2 whitespace-nowrap rounded-full font-semibold transition-all duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#0047FF] focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-55 cursor-pointer",
  {
    variants: {
      variant: {
        primary:
          "bg-[#0047FF] text-white hover:bg-[#0039CC] shadow-[0_10px_22px_-12px_rgba(0,71,255,0.65)] active:translate-y-[0.5px]",
        secondary:
          "bg-white text-[#15213D] border border-[#E9E7DD] hover:border-[#0047FF]/45 hover:text-[#0047FF]",
        ghost:
          "bg-transparent text-[#15213D] hover:bg-[#F6EED9] hover:text-[#0047FF]",
        cream:
          "bg-[#FFF8E7] text-[#0047FF] border border-white/60 hover:bg-white font-bold",
        outlineWhite:
          "bg-transparent text-white border border-white/45 hover:bg-white/10",
        danger:
          "bg-[#D94848] text-white hover:bg-[#B83939]",
        soft:
          "bg-[#EEF3FF] text-[#0047FF] hover:bg-[#DFE8FF]",
      },
      size: {
        sm: "h-9 px-4 text-xs",
        md: "h-10.5 px-5 text-sm",
        lg: "h-12 px-6.5 text-sm sm:text-[15px]",
        icon: "h-9.5 w-9.5 p-0",
      },
    },
    defaultVariants: {
      variant: "primary",
      size: "md",
    },
  }
);

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement>,
    VariantProps<typeof buttonVariants> {}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant, size, ...props }, ref) => (
    <button ref={ref} className={cn(buttonVariants({ variant, size }), className)} {...props} />
  )
);
Button.displayName = "Button";

import Link from "next/link";
import { GraduationCap } from "lucide-react";

export function Logo({
  href = "/",
  inverted = false,
}: {
  href?: string;
  inverted?: boolean;
}) {
  return (
    <Link href={href} className="inline-flex items-center gap-2.5 group shrink-0">
      <span
        className={
          inverted
            ? "flex h-9 w-9 items-center justify-center rounded-xl bg-white text-[#0047FF] shadow-sm transition-transform group-hover:scale-105"
            : "flex h-9 w-9 items-center justify-center rounded-xl bg-[#0047FF] text-white shadow-[0_8px_18px_-8px_rgba(0,71,255,0.65)] transition-transform group-hover:scale-105"
        }
      >
        <GraduationCap className="h-5 w-5" />
      </span>
      <span
        className={
          inverted
            ? "font-[var(--font-display)] text-lg font-extrabold tracking-tight text-white"
            : "font-[var(--font-display)] text-lg font-extrabold tracking-tight text-[#15213D]"
        }
      >
        LearnPath{" "}
        <span className={inverted ? "text-[#FFF8E7]" : "text-[#0047FF]"}>AI</span>
      </span>
    </Link>
  );
}

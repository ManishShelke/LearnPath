import { cn } from "@/lib/utils";

export function ProgressBar({
  value,
  tone = "electric",
  className,
}: {
  value: number;
  tone?: "electric" | "success" | "warning" | "danger";
  className?: string;
}) {
  const clamped = Math.max(0, Math.min(100, Number.isFinite(value) ? value : 0));
  const barColor =
    tone === "success"
      ? "bg-[#16845B]"
      : tone === "warning"
        ? "bg-[#D99A29]"
        : tone === "danger"
          ? "bg-[#D94848]"
          : "bg-[#0047FF]";
  return (
    <div
      role="progressbar"
      aria-valuenow={Math.round(clamped)}
      aria-valuemin={0}
      aria-valuemax={100}
      className={cn("h-2.5 w-full overflow-hidden rounded-full bg-[#F1ECDF]", className)}
    >
      <div
        className={cn("h-full rounded-full transition-all duration-500 ease-out", barColor)}
        style={{ width: `${clamped}%` }}
      />
    </div>
  );
}

export function Skeleton({ className }: { className?: string }) {
  return <div className={cn("animate-pulse rounded-2xl bg-[#EAE4D3]", className)} />;
}

export function EmptyState({
  icon,
  title,
  description,
  action,
}: {
  icon: React.ReactNode;
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="lp-card flex flex-col items-center justify-center py-12 px-6 text-center">
      <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-[#EEF3FF] text-[#0047FF]">
        {icon}
      </div>
      <h3 className="font-[var(--font-display)] text-lg font-bold text-[#15213D]">{title}</h3>
      <p className="mt-1.5 max-w-md text-sm text-[#747B8B] leading-relaxed">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

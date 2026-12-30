import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatShortDate(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  });
}

export function formatDateTime(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    hour: "numeric",
    minute: "2-digit",
  });
}

export function statusColor(status?: string | null): "success" | "warning" | "danger" | "electric" | "muted" {
  switch ((status || "").toLowerCase()) {
    case "strong":
    case "completed":
    case "verified":
    case "confirmed":
      return "success";
    case "good":
    case "developing":
    case "curated_catalog":
    case "in_progress":
    case "active":
      return "electric";
    case "needs_practice":
    case "diagnostic_estimate":
    case "metadata_only":
    case "due":
    case "pending":
      return "warning";
    case "weak":
    case "failed":
    case "unreachable":
      return "danger";
    default:
      return "muted";
  }
}

export function prettyLabel(value?: string | null): string {
  if (!value) return "Not assessed";
  return value
    .replace(/_/g, " ")
    .replace(/\b\w/g, (c) => c.toUpperCase());
}

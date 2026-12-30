import { describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import React from "react";
import LandingPage from "@/app/page";
import { AuthProvider } from "@/hooks/useAuth";
import { ToastProvider } from "@/hooks/useToast";
import { ProgressBar } from "@/components/ui/progress";
import { prettyLabel, statusColor } from "@/lib/utils";

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: vi.fn(), replace: vi.fn() }),
  usePathname: () => "/",
  useSearchParams: () => new URLSearchParams(),
}));

describe("LearnPath AI Frontend", () => {
  it("renders landing page headline, CTAs, and honest preview disclaimer", () => {
    render(
      <AuthProvider>
        <ToastProvider>
          <LandingPage />
        </ToastProvider>
      </AuthProvider>
    );
    expect(screen.getByText(/Every Student Learns Differently/i)).toBeInTheDocument();
    expect(screen.getByText(/Your AI Should Too/i)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Start Learning$/i })).toBeInTheDocument();
    expect(screen.getByText(/Illustrative Preview/i)).toBeInTheDocument();
  });

  it("renders accessible ProgressBar clamped to 0..100", () => {
    render(<ProgressBar value={145} />);
    const bar = screen.getByRole("progressbar");
    expect(bar).toHaveAttribute("aria-valuenow", "100");
  });

  it("formats status labels and semantic tones accurately", () => {
    expect(prettyLabel("diagnostic_estimate")).toBe("Diagnostic Estimate");
    expect(statusColor("strong")).toBe("success");
    expect(statusColor("weak")).toBe("danger");
    expect(statusColor("needs_practice")).toBe("warning");
  });
});

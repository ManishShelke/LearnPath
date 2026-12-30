"use client";

import React, { createContext, useCallback, useContext, useState } from "react";
import { AlertCircle, CheckCircle2, Info, X } from "lucide-react";
import { cn } from "@/lib/utils";

type ToastKind = "success" | "error" | "info";

interface ToastItem {
  id: number;
  title: string;
  description?: string;
  kind: ToastKind;
}

interface ToastContextValue {
  toast: (title: string, description?: string, kind?: ToastKind) => void;
  success: (title: string, description?: string) => void;
  error: (title: string, description?: string) => void;
  info: (title: string, description?: string) => void;
}

const ToastContext = createContext<ToastContextValue | null>(null);

export function ToastProvider({ children }: { children: React.ReactNode }) {
  const [items, setItems] = useState<ToastItem[]>([]);

  const dismiss = useCallback((id: number) => {
    setItems((prev) => prev.filter((item) => item.id !== id));
  }, []);

  const toast = useCallback(
    (title: string, description?: string, kind: ToastKind = "info") => {
      const id = Date.now() + Math.floor(Math.random() * 1000);
      setItems((prev) => [...prev.slice(-3), { id, title, description, kind }]);
      setTimeout(() => dismiss(id), 4500);
    },
    [dismiss]
  );

  const success = useCallback((t: string, d?: string) => toast(t, d, "success"), [toast]);
  const error = useCallback((t: string, d?: string) => toast(t, d, "error"), [toast]);
  const info = useCallback((t: string, d?: string) => toast(t, d, "info"), [toast]);

  return (
    <ToastContext.Provider value={{ toast, success, error, info }}>
      {children}
      <div
        aria-live="polite"
        className="fixed top-20 right-4 z-[100] flex flex-col gap-2.5 max-w-sm w-full pointer-events-none px-4 sm:px-0"
      >
        {items.map((item) => (
          <div
            key={item.id}
            role="status"
            className={cn(
              "pointer-events-auto flex items-start gap-3 rounded-2xl border p-4 shadow-lg bg-white transition-all",
              item.kind === "success" && "border-[#16845B]/30",
              item.kind === "error" && "border-[#D94848]/35",
              item.kind === "info" && "border-[#0047FF]/25"
            )}
          >
            {item.kind === "success" && <CheckCircle2 className="h-5 w-5 text-[#16845B] shrink-0 mt-0.5" />}
            {item.kind === "error" && <AlertCircle className="h-5 w-5 text-[#D94848] shrink-0 mt-0.5" />}
            {item.kind === "info" && <Info className="h-5 w-5 text-[#0047FF] shrink-0 mt-0.5" />}
            <div className="min-w-0 flex-1">
              <p className="text-sm font-semibold text-[#15213D]">{item.title}</p>
              {item.description && (
                <p className="mt-0.5 text-xs text-[#747B8B] leading-relaxed">{item.description}</p>
              )}
            </div>
            <button
              type="button"
              onClick={() => dismiss(item.id)}
              aria-label="Dismiss notification"
              className="text-[#747B8B] hover:text-[#15213D]"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  );
}

export function useToast(): ToastContextValue {
  const ctx = useContext(ToastContext);
  if (!ctx) throw new Error("useToast must be used inside ToastProvider");
  return ctx;
}

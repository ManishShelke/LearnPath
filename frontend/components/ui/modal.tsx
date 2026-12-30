"use client";

import React from "react";
import { X } from "lucide-react";
import { cn } from "@/lib/utils";

interface ModalProps {
  open: boolean;
  onClose: () => void;
  title: string;
  description?: string;
  children: React.ReactNode;
  maxWidthClass?: string;
}

export function Modal({
  open,
  onClose,
  title,
  description,
  children,
  maxWidthClass = "max-w-xl",
}: ModalProps) {
  if (!open) return null;
  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={title}
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
    >
      <div
        className="absolute inset-0 bg-[#15213D]/45 backdrop-blur-[2px]"
        onClick={onClose}
      />
      <div
        className={cn(
          "relative z-10 w-full max-h-[88vh] overflow-y-auto rounded-[28px] border border-[#E9E7DD] bg-[#FFF8E7] p-6 shadow-2xl",
          maxWidthClass
        )}
      >
        <div className="flex items-start justify-between gap-4 mb-5">
          <div>
            <h2 className="font-[var(--font-display)] text-xl font-extrabold text-[#15213D]">
              {title}
            </h2>
            {description && <p className="mt-1 text-sm text-[#747B8B]">{description}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-full border border-[#E9E7DD] bg-white p-2 text-[#747B8B] hover:text-[#15213D]"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
        {children}
      </div>
    </div>
  );
}

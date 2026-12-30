"use client";

import React, { useEffect, useState } from "react";
import { RotateCcw, Sparkles } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardTitle } from "@/components/ui/card";
import { EmptyState, Skeleton } from "@/components/ui/progress";
import { useToast } from "@/hooks/useToast";
import { api } from "@/lib/api";
import { formatShortDate } from "@/lib/utils";
import type { RevisionItem } from "@/types";

export default function RevisionPage() {
  const toast = useToast();
  const [items, setItems] = useState<RevisionItem[]>([]);
  const [revealed, setRevealed] = useState<Record<number, boolean>>({});
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<number | null>(null);

  const load = async () => {
    try {
      setItems(await api.get<RevisionItem[]>("/api/revision/due"));
    } catch {
      toast.error("Failed to load revision queue");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const rateCard = async (revId: number, quality: number) => {
    setBusyId(revId);
    try {
      await api.post("/api/revision/complete", { revision_id: revId, quality });
      toast.success(quality >= 3 ? "Great recall! Next interval extended." : "Marked for sooner review.");
      setRevealed((prev) => ({ ...prev, [revId]: false }));
      await load();
    } catch {
      toast.error("Could not update review");
    } finally {
      setBusyId(null);
    }
  };

  if (loading) return <Skeleton className="h-72 w-full" />;

  const due = items.filter((i) => i.is_due);
  const upcoming = items.filter((i) => !i.is_due && i.status !== "completed");
  const completed = items.filter((i) => i.status === "completed");

  const renderCard = (rev: RevisionItem) => {
    const showBack = Boolean(revealed[rev.id]);
    return (
      <Card key={rev.id} className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap items-center gap-1.5">
            <Badge variant={rev.is_due ? "warning" : rev.status === "completed" ? "success" : "electric"}>
              {rev.is_due ? "Due Today" : rev.status === "completed" ? "Mastered Interval" : "Upcoming"}
            </Badge>
            <Badge variant="cream">{rev.subject_name || "General"}</Badge>
            <Badge variant="muted">Interval: {rev.review_interval_days}d · EF {rev.ease_factor}</Badge>
          </div>
          <span className="text-[11px] text-[#747B8B]">Next: {formatShortDate(rev.next_review_at)}</span>
        </div>

        <div>
          <CardTitle className="text-base">{rev.topic_title}</CardTitle>
          {rev.missed_question_hint && (
            <p className="mt-1 text-xs text-[#D94848]">
              Previously missed: {rev.missed_question_hint}
            </p>
          )}
        </div>

        <div
          className="rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7] p-5 space-y-2 cursor-pointer"
          onClick={() => setRevealed((prev) => ({ ...prev, [rev.id]: !prev[rev.id] }))}
        >
          <p className="text-[11px] font-bold uppercase tracking-wide text-[#0047FF]">
            {showBack ? "Answer & Explanation (Click to hide)" : "Recall Prompt (Click to reveal answer)"}
          </p>
          <p className="text-sm text-[#15213D] leading-relaxed">
            {showBack ? rev.flashcard_back : rev.flashcard_front}
          </p>
        </div>

        {showBack && (
          <div className="space-y-2">
            <p className="text-xs font-semibold text-[#747B8B]">How well did you recall this?</p>
            <div className="flex flex-wrap gap-2">
              {[
                { q: 1, label: "Forgot (Retry tomorrow)", variant: "danger" as const },
                { q: 3, label: "Hard (Short interval)", variant: "secondary" as const },
                { q: 4, label: "Good", variant: "soft" as const },
                { q: 5, label: "Effortless", variant: "primary" as const },
              ].map((b) => (
                <Button key={b.q} size="sm" variant={b.variant} disabled={busyId === rev.id} onClick={() => rateCard(rev.id, b.q)}>
                  {b.label}
                </Button>
              ))}
            </div>
          </div>
        )}
      </Card>
    );
  };

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="electric-grid-bg rounded-[28px] border border-[#0039CC] p-6 sm:p-8 text-white space-y-2">
        <Badge variant="onElectric">
          <RotateCcw className="h-3.5 w-3.5" />
          Spaced Repetition (SM-2)
        </Badge>
        <h1 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold">
          Smart Revision Queue
        </h1>
        <p className="text-sm text-white/85">
          Automatically scheduled from missed and recalled assessment questions. Rate recall honestly to optimize intervals.
        </p>
      </div>

      {items.length === 0 ? (
        <EmptyState
          icon={<Sparkles className="h-6 w-6" />}
          title="No revision cards scheduled yet"
          description="Submit a diagnostic or adaptive quiz—LearnPath AI automatically builds flashcards and SM-2 schedules from your responses."
        />
      ) : (
        <div className="space-y-6">
          <section className="space-y-3">
            <h2 className="font-[var(--font-display)] text-lg font-extrabold text-[#15213D]">
              Due Today ({due.length})
            </h2>
            {due.length ? due.map(renderCard) : <p className="text-sm text-[#747B8B]">All caught up for today!</p>}
          </section>

          {upcoming.length > 0 && (
            <section className="space-y-3">
              <h2 className="font-[var(--font-display)] text-lg font-extrabold text-[#15213D]">
                Upcoming Reviews ({upcoming.length})
              </h2>
              {upcoming.map(renderCard)}
            </section>
          )}

          {completed.length > 0 && (
            <section className="space-y-3">
              <h2 className="font-[var(--font-display)] text-lg font-extrabold text-[#15213D]">
                Completed Intervals ({completed.length})
              </h2>
              {completed.map(renderCard)}
            </section>
          )}
        </div>
      )}
    </div>
  );
}

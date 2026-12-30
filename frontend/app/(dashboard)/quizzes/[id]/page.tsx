"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import {
  AlertCircle,
  ArrowLeft,
  ArrowRight,
  CheckCircle2,
  Clock,
  Flag,
  RotateCcw,
  XCircle,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input, Textarea } from "@/components/ui/input";
import { ProgressBar, Skeleton } from "@/components/ui/progress";
import { useToast } from "@/hooks/useToast";
import { api } from "@/lib/api";
import { cn, prettyLabel } from "@/lib/utils";
import type { QuizResults, QuizSummary } from "@/types";

export default function QuizRunnerPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const toast = useToast();
  const quizId = Number(params.id);

  const [quiz, setQuiz] = useState<QuizSummary | null>(null);
  const [results, setResults] = useState<QuizResults | null>(null);
  const [answers, setAnswers] = useState<Record<number, string>>({});
  const [flagged, setFlagged] = useState<Record<number, boolean>>({});
  const [currentIdx, setCurrentIdx] = useState(0);
  const [secondsLeft, setSecondsLeft] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    api
      .get<QuizSummary>(`/api/quizzes/${quizId}`)
      .then(async (q) => {
        setQuiz(q);
        if (q.status === "submitted") {
          const r = await api.get<QuizResults>(`/api/quizzes/${quizId}/results`);
          setResults(r);
        } else if (q.time_limit_minutes) {
          setSecondsLeft(q.time_limit_minutes * 60);
        }
      })
      .catch((err) => toast.error("Could not load quiz", err instanceof Error ? err.message : undefined))
      .finally(() => setLoading(false));
  }, [quizId, toast]);

  useEffect(() => {
    if (secondsLeft === null || results) return;
    if (secondsLeft <= 0) {
      handleSubmit();
      return;
    }
    const timer = setTimeout(() => setSecondsLeft((s) => (s !== null ? s - 1 : null)), 1000);
    return () => clearTimeout(timer);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [secondsLeft, results]);

  const handleSubmit = async () => {
    if (!quiz || submitting) return;
    setSubmitting(true);
    try {
      const payload = quiz.questions.map((q) => ({
        question_id: q.id,
        answer: answers[q.id] || "",
        flagged_for_review: Boolean(flagged[q.id]),
      }));
      const res = await api.post<QuizResults>(`/api/quizzes/${quizId}/submit`, { answers: payload });
      setResults(res);
      toast.success("Quiz graded!", `You scored ${res.score_percent}% (${res.correct_count}/${res.total_questions}).`);
    } catch (err) {
      toast.error("Submission failed", err instanceof Error ? err.message : undefined);
    } finally {
      setSubmitting(false);
    }
  };

  const handleRetake = async () => {
    if (!quiz) return;
    try {
      const next = await api.post<QuizSummary>("/api/quizzes/generate", {
        course_id: quiz.course_id || undefined,
        topic_id: quiz.topic_id || undefined,
        difficulty: "adaptive",
        question_count: Math.max(4, quiz.total_questions),
        assessment_type: "practice",
      });
      router.push(`/quizzes/${next.id}`);
    } catch {
      toast.error("Could not generate follow-up quiz");
    }
  };

  if (loading) {
    return (
      <div className="space-y-5 max-w-4xl">
        <Skeleton className="h-28 w-full" />
        <Skeleton className="h-72 w-full" />
      </div>
    );
  }

  if (!quiz) {
    return (
      <Card className="max-w-xl">
        <p className="text-sm text-[#D94848] font-semibold">Quiz not found.</p>
        <Link href="/quizzes" className="mt-4 inline-block"><Button variant="secondary" size="sm">Back to Quizzes</Button></Link>
      </Card>
    );
  }

  // Results View
  if (results) {
    return (
      <div className="space-y-6 max-w-4xl">
        <div className="electric-grid-bg rounded-[28px] border border-[#0039CC] p-6 sm:p-8 text-white space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <Badge variant="onElectric">{prettyLabel(results.assessment_type)} · {results.difficulty}</Badge>
            <span className="font-[var(--font-display)] text-3xl font-extrabold">
              {results.score_percent}%
            </span>
          </div>
          <h1 className="font-[var(--font-display)] text-2xl font-extrabold">{results.title}</h1>
          <p className="text-sm text-white/90">{results.feedback_summary}</p>
          <div className="flex flex-wrap gap-2.5 pt-2">
            <Button variant="cream" size="sm" onClick={handleRetake}>
              <RotateCcw className="h-4 w-4" />
              Follow-up Adaptive Practice
            </Button>
            <Link href="/analytics">
              <Button variant="outlineWhite" size="sm">View Updated Analytics</Button>
            </Link>
            <Link href="/learning-path">
              <Button variant="outlineWhite" size="sm">Update My Roadmap</Button>
            </Link>
          </div>
        </div>

        <div className="space-y-4">
          {results.questions.map((qr, i) => (
            <Card key={qr.id} className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <Badge variant="navy">Q{i + 1}</Badge>
                  <Badge variant="cream">{prettyLabel(qr.question_type)}</Badge>
                  {qr.topic_title && <Badge variant="electric">{qr.topic_title}</Badge>}
                </div>
                {qr.needs_manual_review ? (
                  <Badge variant="warning"><AlertCircle className="h-3 w-3" />Needs Review</Badge>
                ) : qr.is_correct ? (
                  <Badge variant="success"><CheckCircle2 className="h-3 w-3" />Correct</Badge>
                ) : (
                  <Badge variant="danger"><XCircle className="h-3 w-3" />Incorrect</Badge>
                )}
              </div>

              <p className="text-sm font-semibold text-[#15213D] leading-relaxed">{qr.question_text}</p>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                <div className="rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7] p-3">
                  <p className="font-bold text-[#747B8B] mb-1">Your Answer</p>
                  <p className="text-[#15213D]">{qr.user_answer || "No answer provided"}</p>
                </div>
                <div className="rounded-2xl border border-[#16845B]/25 bg-[#E8F5EF] p-3">
                  <p className="font-bold text-[#16845B] mb-1">Expected Answer</p>
                  <p className="text-[#15213D]">{qr.correct_answer}</p>
                </div>
              </div>

              <div className="rounded-2xl border border-[#E9E7DD] bg-white p-3.5 text-xs space-y-1">
                <p className="font-bold text-[#0047FF]">Explanation &amp; Feedback</p>
                <p className="text-[#15213D]">{qr.feedback}</p>
                {qr.explanation && <p className="text-[#747B8B] leading-relaxed">{qr.explanation}</p>}
              </div>
            </Card>
          ))}
        </div>
      </div>
    );
  }

  // Active Quiz View
  const q = quiz.questions[currentIdx];
  const answeredCount = quiz.questions.filter((item) => (answers[item.id] || "").trim().length > 0).length;
  const formatTime = (sec: number) => `${Math.floor(sec / 60)}:${String(sec % 60).padStart(2, "0")}`;

  return (
    <div className="space-y-5 max-w-4xl">
      <div className="lp-card p-5 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <div className="flex flex-wrap items-center gap-1.5 mb-1">
              <Badge variant="electric" className="capitalize">{quiz.difficulty}</Badge>
              <Badge variant="cream">{prettyLabel(quiz.assessment_type)}</Badge>
            </div>
            <h1 className="font-[var(--font-display)] text-xl font-extrabold text-[#15213D]">
              {quiz.title}
            </h1>
          </div>
          {secondsLeft !== null && (
            <Badge variant={secondsLeft < 60 ? "danger" : "warning"} className="text-xs px-3.5 py-1.5">
              <Clock className="h-3.5 w-3.5" />
              {formatTime(secondsLeft)}
            </Badge>
          )}
        </div>
        <div className="flex items-center justify-between text-xs font-semibold text-[#747B8B]">
          <span>Question {currentIdx + 1} of {quiz.total_questions}</span>
          <span>{answeredCount}/{quiz.total_questions} answered</span>
        </div>
        <ProgressBar value={(answeredCount / Math.max(1, quiz.total_questions)) * 100} />

        {/* Question Jump Pills */}
        <div className="flex flex-wrap gap-1.5 pt-1">
          {quiz.questions.map((item, idx) => {
            const done = (answers[item.id] || "").trim().length > 0;
            const isFlag = Boolean(flagged[item.id]);
            return (
              <button
                key={item.id}
                type="button"
                onClick={() => setCurrentIdx(idx)}
                className={cn(
                  "h-8 w-8 rounded-full border text-xs font-bold transition-all cursor-pointer",
                  idx === currentIdx
                    ? "border-[#0047FF] bg-[#0047FF] text-white"
                    : isFlag
                      ? "border-[#D99A29] bg-[#FDF5E4] text-[#9A6A10]"
                      : done
                        ? "border-[#16845B]/40 bg-[#E8F5EF] text-[#16845B]"
                        : "border-[#E9E7DD] bg-white text-[#747B8B]"
                )}
              >
                {idx + 1}
              </button>
            );
          })}
        </div>
      </div>

      {q && (
        <Card className="space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex flex-wrap items-center gap-2">
              <Badge variant="navy">{prettyLabel(q.question_type)}</Badge>
              {q.topic_title && <Badge variant="electric">{q.topic_title}</Badge>}
            </div>
            <button
              type="button"
              onClick={() => setFlagged((prev) => ({ ...prev, [q.id]: !prev[q.id] }))}
              className={cn(
                "inline-flex items-center gap-1.5 rounded-full border px-3 py-1 text-xs font-semibold cursor-pointer",
                flagged[q.id]
                  ? "border-[#D99A29] bg-[#FDF5E4] text-[#9A6A10]"
                  : "border-[#E9E7DD] bg-white text-[#747B8B]"
              )}
            >
              <Flag className="h-3.5 w-3.5" />
              {flagged[q.id] ? "Marked for review" : "Mark for review"}
            </button>
          </div>

          <h2 className="font-[var(--font-display)] text-lg font-bold text-[#15213D] leading-relaxed">
            {q.question_text}
          </h2>

          {q.options && q.options.length > 0 ? (
            <div className="space-y-2.5">
              {q.options.map((opt) => {
                const selected = answers[q.id] === opt;
                return (
                  <button
                    key={opt}
                    type="button"
                    onClick={() => setAnswers((prev) => ({ ...prev, [q.id]: opt }))}
                    className={cn(
                      "w-full text-left rounded-2xl border px-4 py-3.5 text-sm font-medium transition-all cursor-pointer",
                      selected
                        ? "border-[#0047FF] bg-[#EEF3FF] text-[#0047FF]"
                        : "border-[#E9E7DD] bg-white text-[#15213D] hover:border-[#0047FF]/45"
                    )}
                  >
                    {opt}
                  </button>
                );
              })}
            </div>
          ) : q.question_type === "fill_blank" ? (
            <Input
              value={answers[q.id] || ""}
              onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
              placeholder="Type your answer…"
            />
          ) : (
            <Textarea
              rows={4}
              value={answers[q.id] || ""}
              onChange={(e) => setAnswers((prev) => ({ ...prev, [q.id]: e.target.value }))}
              placeholder="Write your explanation clearly (key concepts and examples help rubric evaluation)…"
            />
          )}

          <div className="flex flex-wrap items-center justify-between gap-3 pt-4 border-t border-[#E9E7DD]">
            <Button
              type="button"
              variant="secondary"
              disabled={currentIdx === 0}
              onClick={() => setCurrentIdx((i) => Math.max(0, i - 1))}
            >
              <ArrowLeft className="h-4 w-4" />
              Previous
            </Button>

            <div className="flex gap-2.5">
              {currentIdx < quiz.total_questions - 1 ? (
                <Button type="button" onClick={() => setCurrentIdx((i) => i + 1)}>
                  Next Question
                  <ArrowRight className="h-4 w-4" />
                </Button>
              ) : (
                <Button type="button" onClick={handleSubmit} disabled={submitting}>
                  {submitting ? "Grading…" : "Submit & Grade Quiz"}
                  <CheckCircle2 className="h-4 w-4" />
                </Button>
              )}
            </div>
          </div>
        </Card>
      )}
    </div>
  );
}

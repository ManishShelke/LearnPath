"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowRight, CheckCircle2, Compass, Info } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardTitle } from "@/components/ui/card";
import { Label, SelectField } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/progress";
import { useToast } from "@/hooks/useToast";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { CourseItem, QuizSummary, SubjectItem } from "@/types";

export default function DiagnosticAssessmentPage() {
  const router = useRouter();
  const toast = useToast();
  const [subjects, setSubjects] = useState<SubjectItem[]>([]);
  const [courses, setCourses] = useState<CourseItem[]>([]);
  const [subjectId, setSubjectId] = useState<string>("");
  const [selectedTopicIds, setSelectedTopicIds] = useState<number[]>([]);
  const [difficulty, setDifficulty] = useState("adaptive");
  const [count, setCount] = useState(5);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);

  useEffect(() => {
    Promise.all([
      api.get<SubjectItem[]>("/api/subjects"),
      api.get<CourseItem[]>("/api/courses"),
    ])
      .then(([s, c]) => {
        setSubjects(s);
        setCourses(c);
        if (s.length) setSubjectId(String(s[0].id));
      })
      .catch(() => toast.error("Failed to load subjects"))
      .finally(() => setLoading(false));
  }, [toast]);

  const filteredCourses = courses.filter((c) => !subjectId || String(c.subject_id) === subjectId);
  const availableTopics = filteredCourses.flatMap((c) => c.topics);

  const toggleTopic = (id: number) => {
    setSelectedTopicIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleStart = async () => {
    setStarting(true);
    try {
      const quiz = await api.post<QuizSummary>("/api/quizzes/generate", {
        subject_id: subjectId ? Number(subjectId) : undefined,
        topic_ids: selectedTopicIds,
        difficulty,
        question_count: count,
        assessment_type: "diagnostic",
      });
      toast.success("Diagnostic ready!", "Answer what you know — explanations appear right after submission.");
      router.push(`/quizzes/${quiz.id}`);
    } catch (err) {
      toast.error("Could not start diagnostic", err instanceof Error ? err.message : undefined);
    } finally {
      setStarting(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-5">
        <Skeleton className="h-36 w-full rounded-[28px]" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-4xl">
      <div className="electric-grid-bg rounded-[28px] border border-[#0039CC] p-6 sm:p-8 text-white space-y-2.5">
        <Badge variant="onElectric">
          <Compass className="h-3.5 w-3.5" />
          Initial Diagnostic Assessment
        </Badge>
        <h1 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold">
          Discover where you stand today
        </h1>
        <p className="max-w-2xl text-sm text-white/85 leading-relaxed">
          Choose only the subjects and topics you want to assess. We mix multiple-choice, true/false, and short-answer items so your starting roadmap isn&apos;t overwhelming.
        </p>
      </div>

      <div className="rounded-2xl border border-[#D99A29]/30 bg-[#FDF5E4] p-4 flex items-start gap-3 text-xs text-[#7E570E]">
        <Info className="h-4.5 w-4.5 shrink-0 mt-0.5" />
        <p className="leading-relaxed">
          <strong>Diagnostic Estimates vs. Confirmed Mastery:</strong> Results from a diagnostic test establish a <em>preliminary estimate</em> only. Topics become marked <strong>Confirmed</strong> after repeated graded assessment evidence.
        </p>
      </div>

      <Card className="space-y-5">
        <div>
          <CardTitle>Configure your diagnostic check</CardTitle>
          <CardDescription>Pick a subject, optionally narrow to specific topics, and keep it short.</CardDescription>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <Label htmlFor="diag-subj">Subject</Label>
            <SelectField
              id="diag-subj"
              value={subjectId}
              onChange={(e) => {
                setSubjectId(e.target.value);
                setSelectedTopicIds([]);
              }}
            >
              {subjects.map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </SelectField>
          </div>
          <div>
            <Label htmlFor="diag-diff">Difficulty</Label>
            <SelectField id="diag-diff" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
              <option value="adaptive">Adaptive</option>
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </SelectField>
          </div>
          <div>
            <Label htmlFor="diag-count">Questions</Label>
            <SelectField id="diag-count" value={String(count)} onChange={(e) => setCount(Number(e.target.value))}>
              <option value="4">4 (Quick ~4 min)</option>
              <option value="5">5 (Balanced ~6 min)</option>
              <option value="8">8 (Thorough ~10 min)</option>
            </SelectField>
          </div>
        </div>

        <div>
          <Label>Focus Topics (leave empty to sample the whole subject)</Label>
          <div className="flex flex-wrap gap-2 mt-2">
            {availableTopics.map((t) => {
              const active = selectedTopicIds.includes(t.id);
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => toggleTopic(t.id)}
                  className={cn(
                    "inline-flex items-center gap-1.5 rounded-full border px-3.5 py-2 text-xs font-semibold transition-all cursor-pointer",
                    active
                      ? "border-[#0047FF] bg-[#0047FF] text-white"
                      : "border-[#E9E7DD] bg-white text-[#15213D] hover:border-[#0047FF]/45"
                  )}
                >
                  {active && <CheckCircle2 className="h-3.5 w-3.5" />}
                  {t.title}
                </button>
              );
            })}
            {!availableTopics.length && (
              <p className="text-xs text-[#747B8B]">No topics found for this subject yet.</p>
            )}
          </div>
        </div>

        <div className="pt-2">
          <Button size="lg" onClick={handleStart} disabled={starting || !subjectId}>
            {starting ? "Preparing Diagnostic…" : "Start Diagnostic Assessment"}
            <ArrowRight className="h-4.5 w-4.5" />
          </Button>
        </div>
      </Card>
    </div>
  );
}

"use client";

import React, { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowRight, CheckCircle2, Clock, HelpCircle, Plus } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, SelectField } from "@/components/ui/input";
import { EmptyState, Skeleton } from "@/components/ui/progress";
import { useToast } from "@/hooks/useToast";
import { api } from "@/lib/api";
import { formatShortDate, prettyLabel } from "@/lib/utils";
import type { CourseItem, QuizSummary, SubjectItem, UploadedDoc } from "@/types";

function QuizzesPageInner() {
  const router = useRouter();
  const params = useSearchParams();
  const toast = useToast();
  const [quizzes, setQuizzes] = useState<QuizSummary[]>([]);
  const [subjects, setSubjects] = useState<SubjectItem[]>([]);
  const [courses, setCourses] = useState<CourseItem[]>([]);
  const [docs, setDocs] = useState<UploadedDoc[]>([]);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  const [subjectId, setSubjectId] = useState("");
  const [topicId, setTopicId] = useState(params.get("topic") || "");
  const [difficulty, setDifficulty] = useState("adaptive");
  const [count, setCount] = useState(6);
  const [timeLimit, setTimeLimit] = useState("");
  const [docId, setDocId] = useState("");

  useEffect(() => {
    Promise.all([
      api.get<QuizSummary[]>("/api/quizzes"),
      api.get<SubjectItem[]>("/api/subjects"),
      api.get<CourseItem[]>("/api/courses"),
      api.get<UploadedDoc[]>("/api/documents"),
    ])
      .then(([qz, s, c, d]) => {
        setQuizzes(qz);
        setSubjects(s);
        setCourses(c);
        setDocs(d.filter((x) => x.status === "processed"));
      })
      .catch(() => toast.error("Failed to load quizzes"))
      .finally(() => setLoading(false));
  }, [toast]);

  const availableTopics = courses
    .filter((c) => !subjectId || String(c.subject_id) === subjectId)
    .flatMap((c) => c.topics);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    setGenerating(true);
    try {
      const created = await api.post<QuizSummary>("/api/quizzes/generate", {
        subject_id: subjectId ? Number(subjectId) : undefined,
        topic_id: topicId ? Number(topicId) : undefined,
        difficulty,
        question_count: Number(count),
        assessment_type: "adaptive_quiz",
        time_limit_minutes: timeLimit ? Number(timeLimit) : undefined,
        document_id: docId ? Number(docId) : undefined,
      });
      toast.success("Adaptive quiz generated!");
      router.push(`/quizzes/${created.id}`);
    } catch (err) {
      toast.error("Could not generate quiz", err instanceof Error ? err.message : undefined);
    } finally {
      setGenerating(false);
    }
  };

  if (loading) {
    return (
      <div className="space-y-5">
        <Skeleton className="h-44 w-full" />
        <Skeleton className="h-64 w-full" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="electric-grid-bg rounded-[28px] border border-[#0039CC] p-6 sm:p-8 text-white space-y-2">
        <Badge variant="onElectric">
          <HelpCircle className="h-3.5 w-3.5" />
          Adaptive Quiz Engine
        </Badge>
        <h1 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold">
          Practice matched to your mastery
        </h1>
        <p className="text-sm text-white/85 max-w-2xl">
          Difficulty adapts using rolling mastery history—never a single isolated response. Answers stay hidden until you submit.
        </p>
      </div>

      <Card>
        <CardHeader>
          <div>
            <CardTitle>Generate a New Quiz</CardTitle>
            <CardDescription>Choose a subject, specific topic, or ground questions in an uploaded document.</CardDescription>
          </div>
        </CardHeader>
        <form onSubmit={handleGenerate} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          <div>
            <Label htmlFor="qz-subj">Subject</Label>
            <SelectField
              id="qz-subj"
              value={subjectId}
              onChange={(e) => {
                setSubjectId(e.target.value);
                setTopicId("");
              }}
            >
              <option value="">All Subjects</option>
              {subjects.map((s) => (
                <option key={s.id} value={s.id}>{s.name}</option>
              ))}
            </SelectField>
          </div>
          <div>
            <Label htmlFor="qz-topic">Topic (optional)</Label>
            <SelectField id="qz-topic" value={topicId} onChange={(e) => setTopicId(e.target.value)}>
              <option value="">All topics in selection</option>
              {availableTopics.map((t) => (
                <option key={t.id} value={t.id}>{t.title}</option>
              ))}
            </SelectField>
          </div>
          <div>
            <Label htmlFor="qz-diff">Difficulty</Label>
            <SelectField id="qz-diff" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
              <option value="adaptive">Adaptive (Recommended)</option>
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </SelectField>
          </div>
          <div>
            <Label htmlFor="qz-count">Questions</Label>
            <Input id="qz-count" type="number" min={2} max={20} value={count} onChange={(e) => setCount(Number(e.target.value))} />
          </div>
          <div>
            <Label htmlFor="qz-timer">Time Limit in Minutes (optional)</Label>
            <Input id="qz-timer" type="number" min={1} max={180} placeholder="No limit" value={timeLimit} onChange={(e) => setTimeLimit(e.target.value)} />
          </div>
          <div>
            <Label htmlFor="qz-doc">Source Document (optional RAG)</Label>
            <SelectField id="qz-doc" value={docId} onChange={(e) => setDocId(e.target.value)}>
              <option value="">Curriculum Question Bank</option>
              {docs.map((d) => (
                <option key={d.id} value={d.id}>{d.filename}</option>
              ))}
            </SelectField>
          </div>
          <div className="sm:col-span-2 lg:col-span-3 pt-1">
            <Button type="submit" size="lg" disabled={generating}>
              <Plus className="h-4.5 w-4.5" />
              {generating ? "Generating Quiz…" : "Generate & Start Quiz"}
            </Button>
          </div>
        </form>
      </Card>

      <section className="space-y-3">
        <h2 className="font-[var(--font-display)] text-xl font-extrabold text-[#15213D]">
          Your Quiz History
        </h2>
        {quizzes.length === 0 ? (
          <EmptyState
            icon={<HelpCircle className="h-6 w-6" />}
            title="No quizzes taken yet"
            description="Generate your first adaptive quiz above to start tracking verified topic mastery."
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {quizzes.map((q) => (
              <div key={q.id} className="lp-card-interactive p-5 flex items-center justify-between gap-4">
                <div className="min-w-0 space-y-1.5">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge variant={q.status === "submitted" ? "success" : "warning"}>
                      {q.status === "submitted" ? <CheckCircle2 className="h-3 w-3" /> : <Clock className="h-3 w-3" />}
                      {prettyLabel(q.status)}
                    </Badge>
                    <Badge variant="electric" className="capitalize">{q.difficulty}</Badge>
                    <Badge variant="cream">{prettyLabel(q.assessment_type)}</Badge>
                  </div>
                  <h3 className="font-[var(--font-display)] text-base font-bold text-[#15213D] truncate">
                    {q.title}
                  </h3>
                  <p className="text-xs text-[#747B8B]">
                    {q.total_questions} questions · {formatShortDate(q.submitted_at || q.started_at)}
                    {q.score_percent != null ? ` · Score: ${q.score_percent}%` : ""}
                  </p>
                </div>
                <Link href={`/quizzes/${q.id}`} className="shrink-0">
                  <Button variant={q.status === "submitted" ? "secondary" : "primary"} size="sm">
                    {q.status === "submitted" ? "Review" : "Continue"}
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Button>
                </Link>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}

export default function QuizzesPage() {
  return (
    <Suspense fallback={<Skeleton className="h-64 w-full" />}>
      <QuizzesPageInner />
    </Suspense>
  );
}

"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import {
  ArrowRight,
  Bot,
  Calendar,
  CheckCircle2,
  Compass,
  Flame,
  HelpCircle,
  Map,
  RotateCcw,
  Sparkles,
  Target,
  TrendingUp,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { EmptyState, ProgressBar, Skeleton } from "@/components/ui/progress";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api";
import { prettyLabel, statusColor } from "@/lib/utils";
import type {
  LearningPathItem,
  PerformanceOverview,
  RecommendationItem,
  RevisionItem,
  TaskItem,
} from "@/types";

export default function DashboardPage() {
  const { user, studyStreakDays } = useAuth();
  const [perf, setPerf] = useState<PerformanceOverview | null>(null);
  const [recs, setRecs] = useState<RecommendationItem[]>([]);
  const [paths, setPaths] = useState<LearningPathItem[]>([]);
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [revisions, setRevisions] = useState<RevisionItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    Promise.all([
      api.get<PerformanceOverview>("/api/performance/overview"),
      api.get<RecommendationItem[]>("/api/recommendations"),
      api.get<LearningPathItem[]>("/api/learning-paths"),
      api.get<TaskItem[]>("/api/learning-tasks"),
      api.get<RevisionItem[]>("/api/revision/due"),
    ])
      .then(([p, r, lp, tk, rev]) => {
        if (!active) return;
        setPerf(p);
        setRecs(r);
        setPaths(lp);
        setTasks(tk);
        setRevisions(rev);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Failed to load dashboard data.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return (
      <div className="space-y-6">
        <Skeleton className="h-36 w-full rounded-[28px]" />
        <div className="grid grid-cols-2 lg:grid-cols-6 gap-4">
          {Array.from({ length: 6 }).map((_, i) => (
            <Skeleton key={i} className="h-24 w-full" />
          ))}
        </div>
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <Skeleton className="h-72 lg:col-span-2" />
          <Skeleton className="h-72" />
        </div>
      </div>
    );
  }

  const activePath = paths.find((p) => p.status === "active") || paths[0];
  const pendingTasks = tasks.filter((t) => t.status !== "completed" && t.status !== "skipped").slice(0, 5);
  const dueRevisions = revisions.filter((r) => r.is_due);
  const firstName = user?.name.split(" ")[0] || "Learner";

  const stats = [
    { label: "Overall Progress", value: `${perf?.overall_progress ?? 0}%`, sub: `${perf?.assessed_topics_count ?? 0} ${(perf?.assessed_topics_count ?? 0) === 1 ? "topic" : "topics"} assessed` },
    { label: "Active Paths", value: `${paths.filter((p) => p.status === "active").length}`, sub: "Personalized roadmaps" },
    { label: "Completed Tasks", value: `${perf?.completed_tasks_count ?? 0}`, sub: `of ${perf?.total_tasks_count ?? 0} planned` },
    { label: "Quiz Average", value: perf?.assessments_completed ? `${perf.quiz_average}%` : "—", sub: `${perf?.assessments_completed ?? 0} ${(perf?.assessments_completed ?? 0) === 1 ? "attempt" : "attempts"}` },
    { label: "Study Streak", value: `${studyStreakDays}d`, sub: `${perf?.consistency_days_30d ?? 0} active days (30d)` },
    { label: "Revisions Due", value: `${dueRevisions.length}`, sub: "Spaced recall queue" },
  ];

  const subjectChart = (perf?.subject_breakdown || []).slice(0, 6).map((s) => ({
    name: s.subject_name.length > 13 ? s.subject_name.slice(0, 12) + "…" : s.subject_name,
    mastery: s.average_mastery,
  }));

  return (
    <div className="space-y-6">
      {error && (
        <div className="rounded-2xl border border-[#D94848]/35 bg-[#FDECEC] p-4 text-sm font-medium text-[#D94848]">
          {error}
        </div>
      )}

      {/* Hero Greeting Banner */}
      <section className="electric-grid-bg rounded-[28px] border border-[#0039CC] p-6 sm:p-8 text-white shadow-[0_18px_40px_-20px_rgba(0,71,255,0.45)]">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-5">
          <div className="space-y-2">
            <Badge variant="onElectric">
              <Sparkles className="h-3.5 w-3.5" />
              Your Adaptive Workspace
            </Badge>
            <h1 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold tracking-tight">
              Welcome back, {firstName}.
            </h1>
            <p className="max-w-xl text-sm text-white/85 leading-relaxed">
              {perf?.insights?.[0] ||
                "Start with a quick diagnostic assessment to map your real strengths and knowledge gaps."}
            </p>
          </div>
          <div className="flex flex-wrap gap-2.5 shrink-0">
            <Link href="/assessment">
              <Button variant="cream">
                <Compass className="h-4 w-4" />
                Diagnostic Test
              </Button>
            </Link>
            <Link href="/tutor">
              <Button variant="outlineWhite">
                <Bot className="h-4 w-4" />
                Ask AI Tutor
              </Button>
            </Link>
          </div>
        </div>
      </section>

      {/* 6 Overview Cards */}
      <section className="grid grid-cols-2 sm:grid-cols-3 xl:grid-cols-6 gap-3.5">
        {stats.map((st) => (
          <div key={st.label} className="lp-card p-4 space-y-1">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-[#747B8B]">
              {st.label}
            </p>
            <p className="font-[var(--font-display)] text-2xl font-extrabold text-[#15213D]">
              {st.value}
            </p>
            <p className="text-[11px] text-[#747B8B] truncate">{st.sub}</p>
          </div>
        ))}
      </section>

      {/* Continue Learning + Smart Revision + AI Tutor Shortcut */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <Card className="lg:col-span-2">
          <CardHeader>
            <div>
              <Badge variant="electric">Continue Learning</Badge>
              <CardTitle className="mt-2">
                {activePath ? activePath.title : "Build Your First Learning Path"}
              </CardTitle>
              <CardDescription>
                {activePath
                  ? activePath.goal
                  : "Generate a prerequisite-ordered roadmap tailored to your goals and weekly hours."}
              </CardDescription>
            </div>
            <Link href="/learning-path">
              <Button variant="soft" size="sm">
                {activePath ? "Open Path" : "Create Path"}
                <ArrowRight className="h-3.5 w-3.5" />
              </Button>
            </Link>
          </CardHeader>
          {activePath ? (
            <div className="space-y-3">
              <div className="flex items-center justify-between text-xs font-semibold text-[#15213D]">
                <span>Schedule task progress</span>
                <span>{activePath.progress_percent}%</span>
              </div>
              <ProgressBar value={activePath.progress_percent} tone="electric" />
              <p className="text-xs text-[#747B8B]">
                Weekly pace: {activePath.weekly_hours} hrs/week · {activePath.tasks.filter((t) => t.status === "completed").length}/{activePath.tasks.length} tasks completed. Topic mastery updates only via graded assessments.
              </p>
            </div>
          ) : (
            <div className="flex flex-wrap gap-2.5">
              <Link href="/learning-path"><Button size="sm"><Map className="h-4 w-4" />Generate My Roadmap</Button></Link>
              <Link href="/quizzes"><Button variant="secondary" size="sm"><HelpCircle className="h-4 w-4" />Take a Quick Quiz</Button></Link>
            </div>
          )}
        </Card>

        <Card className="flex flex-col justify-between gap-4">
          <div className="space-y-2">
            <Badge variant={dueRevisions.length > 0 ? "warning" : "success"}>
              <RotateCcw className="h-3 w-3" />
              Smart Revision
            </Badge>
            <CardTitle>
              {dueRevisions.length > 0
                ? `${dueRevisions.length} topic(s) due today`
                : "You're caught up on reviews"}
            </CardTitle>
            <CardDescription>
              {dueRevisions.length > 0
                ? `Next up: ${dueRevisions[0].topic_title}. Short recall beats cramming.`
                : "Submit a diagnostic or adaptive quiz to populate your spaced-repetition queue."}
            </CardDescription>
          </div>
          <Link href="/revision">
            <Button variant={dueRevisions.length > 0 ? "primary" : "secondary"} size="sm" className="w-full">
              {dueRevisions.length > 0 ? "Start Recall Session" : "Open Revision Queue"}
              <ArrowRight className="h-3.5 w-3.5" />
            </Button>
          </Link>
        </Card>
      </section>

      {/* Recommended For You */}
      <section className="space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="font-[var(--font-display)] text-xl font-extrabold text-[#15213D]">
              Recommended For You
            </h2>
            <p className="text-xs text-[#747B8B]">
              Ranked with explainable heuristics: knowledge gap (30%), prerequisites (25%), goals (20%), difficulty (15%), format &amp; language (10%).
            </p>
          </div>
          <Link href="/resources">
            <Button variant="secondary" size="sm">Discover More Resources</Button>
          </Link>
        </div>

        {recs.length === 0 ? (
          <EmptyState
            icon={<Target className="h-6 w-6" />}
            title="No recommendations yet"
            description="Complete onboarding or take a diagnostic test to receive personalized next steps."
            action={<Link href="/assessment"><Button size="sm">Start Diagnostic</Button></Link>}
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {recs.slice(0, 6).map((rec) => (
              <div key={rec.id} className="lp-card-interactive p-5 flex flex-col justify-between gap-4">
                <div className="space-y-2.5">
                  <div className="flex flex-wrap items-center gap-1.5">
                    <Badge variant="electric">{rec.subject_name}</Badge>
                    <Badge variant="cream" className="capitalize">{rec.difficulty}</Badge>
                    <Badge variant="muted">{rec.estimated_minutes} min</Badge>
                  </div>
                  <h3 className="font-[var(--font-display)] text-base font-bold text-[#15213D]">
                    {rec.title}
                  </h3>
                  <p className="text-xs text-[#747B8B] leading-relaxed">{rec.reason}</p>
                </div>
                <div className="flex items-center justify-between gap-2 pt-2 border-t border-[#E9E7DD]">
                  <Link href={rec.topic_id ? `/quizzes?topic=${rec.topic_id}` : "/quizzes"} className="flex-1">
                    <Button size="sm" className="w-full">
                      Start Learning
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Button>
                  </Link>
                  {rec.material_url && (
                    <a
                      href={rec.material_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-xs font-semibold text-[#0047FF] hover:underline px-2 whitespace-nowrap"
                    >
                      Docs ↗
                    </a>
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </section>

      {/* Performance Overview + Areas to Improve + Daily Goals */}
      <section className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <Card className="lg:col-span-2">
          <CardHeader>
            <div>
              <CardTitle>Subject Mastery Overview</CardTitle>
              <CardDescription>Computed from your graded assessments (0–100%). Unassessed subjects stay at 0%.</CardDescription>
            </div>
            <Link href="/analytics">
              <Button variant="ghost" size="sm">Full Analytics →</Button>
            </Link>
          </CardHeader>
          <div className="h-64 w-full">
            {subjectChart.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={subjectChart} margin={{ top: 8, right: 8, left: -18, bottom: 0 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#E9E7DD" vertical={false} />
                  <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#747B8B" }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#747B8B" }} />
                  <Tooltip
                    contentStyle={{
                      borderRadius: "16px",
                      border: "1px solid #E9E7DD",
                      fontSize: "12px",
                    }}
                  />
                  <Bar dataKey="mastery" fill="#0047FF" radius={[10, 10, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="flex h-full items-center justify-center text-sm text-[#747B8B]">
                No subject data yet.
              </div>
            )}
          </div>
        </Card>

        <div className="space-y-5">
          <Card>
            <CardHeader>
              <div>
                <CardTitle className="text-base">Areas to Improve</CardTitle>
                <CardDescription className="text-xs">Weakest recorded topics</CardDescription>
              </div>
              <TrendingUp className="h-4.5 w-4.5 text-[#D99A29]" />
            </CardHeader>
            {perf?.weakest_concepts?.length ? (
              <div className="space-y-3">
                {perf.weakest_concepts.slice(0, 4).map((t) => (
                  <div key={t.topic_id} className="space-y-1">
                    <div className="flex items-center justify-between gap-2 text-xs font-semibold">
                      <span className="truncate text-[#15213D]">{t.topic_title}</span>
                      <Badge variant={statusColor(t.confidence_level) === "warning" ? "warning" : "danger"}>
                        {t.mastery_score?.toFixed(0)}%
                      </Badge>
                    </div>
                    <ProgressBar value={t.mastery_score || 0} tone={(t.mastery_score || 0) < 45 ? "danger" : "warning"} />
                  </div>
                ))}
              </div>
            ) : (
              <p className="text-xs text-[#747B8B]">
                No knowledge gaps recorded yet. Take a diagnostic assessment to identify areas to practice.
              </p>
            )}
          </Card>

          <Card>
            <CardHeader>
              <div>
                <CardTitle className="text-base">Daily Study Goals</CardTitle>
                <CardDescription className="text-xs">Upcoming planned tasks</CardDescription>
              </div>
              <Calendar className="h-4.5 w-4.5 text-[#0047FF]" />
            </CardHeader>
            {pendingTasks.length ? (
              <ul className="space-y-2">
                {pendingTasks.slice(0, 4).map((tk) => (
                  <li key={tk.id} className="flex items-center gap-2.5 text-xs">
                    <CheckCircle2 className="h-4 w-4 text-[#E9E7DD] shrink-0" />
                    <span className="truncate text-[#15213D] flex-1">{tk.title}</span>
                    <span className="text-[#747B8B] shrink-0">{tk.estimated_minutes}m</span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-[#747B8B]">
                No pending study tasks. Create a learning path or add a task in Study Planner.
              </p>
            )}
            <Link href="/schedule" className="mt-3 block text-xs font-semibold text-[#0047FF] hover:underline">
              Open Study Planner →
            </Link>
          </Card>
        </div>
      </section>

      {perf?.disclaimer && (
        <p className="text-[11px] text-[#747B8B] text-center flex items-center justify-center gap-1.5">
          <Flame className="h-3.5 w-3.5 text-[#D99A29]" />
          {perf.disclaimer}
        </p>
      )}
    </div>
  );
}

"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { CheckCircle2, Circle, Map, Plus, Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, SelectField } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { EmptyState, ProgressBar, Skeleton } from "@/components/ui/progress";
import { useToast } from "@/hooks/useToast";
import { api } from "@/lib/api";
import { cn, prettyLabel, statusColor } from "@/lib/utils";
import type { CourseItem, LearningPathItem, TaskItem } from "@/types";

export default function LearningPathPage() {
  const toast = useToast();
  const [paths, setPaths] = useState<LearningPathItem[]>([]);
  const [courses, setCourses] = useState<CourseItem[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [openCreate, setOpenCreate] = useState(false);
  const [creating, setCreating] = useState(false);

  const [goal, setGoal] = useState("");
  const [courseId, setCourseId] = useState("");
  const [weeklyHours, setWeeklyHours] = useState(7);
  const [targetDate, setTargetDate] = useState("");

  const loadAll = async () => {
    try {
      const [lp, cr] = await Promise.all([
        api.get<LearningPathItem[]>("/api/learning-paths"),
        api.get<CourseItem[]>("/api/courses"),
      ]);
      setPaths(lp);
      setCourses(cr);
      if (lp.length && selectedId === null) setSelectedId(lp[0].id);
    } catch {
      toast.error("Failed to load learning paths");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleGenerate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!goal.trim()) return;
    setCreating(true);
    try {
      const lp = await api.post<LearningPathItem>("/api/learning-paths/generate", {
        goal: goal.trim(),
        course_id: courseId ? Number(courseId) : undefined,
        weekly_hours: Number(weeklyHours) || 7,
        target_completion_date: targetDate || undefined,
      });
      setPaths((prev) => [lp, ...prev]);
      setSelectedId(lp.id);
      setOpenCreate(false);
      setGoal("");
      toast.success("Learning path created!", `${lp.tasks.length} study tasks scheduled.`);
    } catch (err) {
      toast.error("Could not generate path", err instanceof Error ? err.message : undefined);
    } finally {
      setCreating(false);
    }
  };

  const toggleTaskComplete = async (task: TaskItem) => {
    try {
      if (task.status === "completed") {
        await api.patch(`/api/learning-tasks/${task.id}`, { status: "pending" });
      } else {
        await api.post(`/api/learning-tasks/${task.id}/complete`);
      }
      await loadAll();
    } catch {
      toast.error("Could not update task");
    }
  };

  const handleDeletePath = async (id: number) => {
    try {
      await api.del(`/api/learning-paths/${id}`);
      const remaining = paths.filter((p) => p.id !== id);
      setPaths(remaining);
      setSelectedId(remaining[0]?.id ?? null);
      toast.info("Learning path deleted");
    } catch {
      toast.error("Could not delete path");
    }
  };

  const activePath = paths.find((p) => p.id === selectedId) || paths[0];

  if (loading) {
    return (
      <div className="space-y-5">
        <Skeleton className="h-36 w-full rounded-[28px]" />
        <Skeleton className="h-80 w-full" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="electric-grid-bg rounded-[28px] border border-[#0039CC] p-6 sm:p-8 text-white flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-2">
          <Badge variant="onElectric">
            <Map className="h-3.5 w-3.5" />
            My Learning Path
          </Badge>
          <h1 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold">
            Personalized prerequisite roadmap
          </h1>
          <p className="text-sm text-white/85 max-w-xl">
            Prioritizes weak topics first while respecting prerequisites and realistic weekly study caps.
          </p>
        </div>
        <Button variant="cream" onClick={() => setOpenCreate(true)}>
          <Plus className="h-4 w-4" />
          New Learning Path
        </Button>
      </div>

      {paths.length === 0 ? (
        <EmptyState
          icon={<Map className="h-6 w-6" />}
          title="No learning paths created yet"
          description="Set a learning goal and weekly availability to generate your first structured roadmap."
          action={<Button onClick={() => setOpenCreate(true)}>Generate My Learning Path</Button>}
        />
      ) : (
        <>
          <div className="flex flex-wrap gap-2">
            {paths.map((lp) => (
              <button
                key={lp.id}
                type="button"
                onClick={() => setSelectedId(lp.id)}
                className={cn(
                  "rounded-full border px-4 py-2 text-xs font-semibold transition-all cursor-pointer",
                  activePath?.id === lp.id
                    ? "border-[#0047FF] bg-[#0047FF] text-white"
                    : "border-[#E9E7DD] bg-white text-[#15213D]"
                )}
              >
                {lp.title} ({lp.progress_percent}%)
              </button>
            ))}
          </div>

          {activePath && (
            <div className="space-y-5">
              <Card>
                <CardHeader>
                  <div>
                    <CardTitle>{activePath.title}</CardTitle>
                    <CardDescription>
                      Goal: {activePath.goal} · {activePath.weekly_hours} hrs/week
                      {activePath.roadmap_data?.daily_cap_minutes ? ` · Daily cap ~${activePath.roadmap_data.daily_cap_minutes} min` : ""}
                    </CardDescription>
                  </div>
                  <Button variant="ghost" size="icon" aria-label="Delete path" onClick={() => handleDeletePath(activePath.id)}>
                    <Trash2 className="h-4 w-4 text-[#D94848]" />
                  </Button>
                </CardHeader>
                <div className="space-y-2">
                  <div className="flex justify-between text-xs font-semibold text-[#15213D]">
                    <span>Task completion</span>
                    <span>{activePath.progress_percent}%</span>
                  </div>
                  <ProgressBar value={activePath.progress_percent} tone="success" />
                  <p className="text-[11px] text-[#747B8B]">
                    {activePath.roadmap_data?.note || "Completing a task checks off your schedule; mastery updates strictly from graded assessments."}
                  </p>
                </div>
              </Card>

              {/* Stages */}
              <div className="space-y-4">
                {(activePath.roadmap_data?.stages || []).map((stage) => (
                  <Card key={stage.title} className="space-y-4">
                    <div className="flex items-center justify-between gap-2">
                      <h2 className="font-[var(--font-display)] text-lg font-extrabold text-[#15213D]">
                        {stage.title}
                      </h2>
                      <Badge variant="cream">{stage.items.length} module(s)</Badge>
                    </div>
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-3.5">
                      {stage.items.map((item, idx) => (
                        <div key={`${item.title}-${idx}`} className="rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7]/70 p-4 space-y-2.5">
                          <div className="flex flex-wrap items-center gap-1.5">
                            <Badge variant="electric" className="capitalize">{item.difficulty}</Badge>
                            <Badge variant={statusColor(item.mastery_status)}>
                              {prettyLabel(item.mastery_status)}
                              {item.mastery_score != null ? ` (${item.mastery_score}%)` : ""}
                            </Badge>
                            <Badge variant="muted">{item.estimated_minutes}m</Badge>
                          </div>
                          <h3 className="font-bold text-sm text-[#15213D]">{item.title}</h3>
                          <p className="text-xs text-[#747B8B]">{item.priority_note}</p>
                          {item.prerequisites?.length > 0 && (
                            <p className="text-[11px] text-[#747B8B]">
                              Prerequisites: <strong className="text-[#15213D]">{item.prerequisites.join(", ")}</strong>
                            </p>
                          )}
                          <div className="flex flex-wrap gap-2 pt-1">
                            {item.topic_id && (
                              <Link href={`/quizzes?topic=${item.topic_id}`}>
                                <Button size="sm" variant="soft">Practice Topic</Button>
                              </Link>
                            )}
                            {item.resources?.slice(0, 1).map((r) => (
                              <a key={r.id} href={r.url} target="_blank" rel="noopener noreferrer">
                                <Button size="sm" variant="secondary">Resource ↗</Button>
                              </a>
                            ))}
                          </div>
                        </div>
                      ))}
                    </div>
                  </Card>
                ))}
              </div>

              {/* Actionable Task Checklist */}
              <Card className="space-y-3">
                <CardTitle>Scheduled Tasks</CardTitle>
                <div className="divide-y divide-[#E9E7DD]">
                  {activePath.tasks.map((tk) => (
                    <div key={tk.id} className="flex items-center gap-3 py-3">
                      <button
                        type="button"
                        onClick={() => toggleTaskComplete(tk)}
                        aria-label={`Mark ${tk.title} ${tk.status === "completed" ? "pending" : "complete"}`}
                        className="shrink-0 cursor-pointer"
                      >
                        {tk.status === "completed" ? (
                          <CheckCircle2 className="h-5 w-5 text-[#16845B]" />
                        ) : (
                          <Circle className="h-5 w-5 text-[#C8C3B2] hover:text-[#0047FF]" />
                        )}
                      </button>
                      <div className="flex-1 min-w-0">
                        <p className={cn("text-sm font-semibold", tk.status === "completed" ? "line-through text-[#747B8B]" : "text-[#15213D]")}>
                          {tk.title}
                        </p>
                        <p className="text-xs text-[#747B8B] truncate">{tk.description}</p>
                      </div>
                      <Badge variant="cream" className="shrink-0">{tk.estimated_minutes}m</Badge>
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          )}
        </>
      )}

      <Modal open={openCreate} onClose={() => setOpenCreate(false)} title="Generate Personalized Learning Path" description="We order topics by prerequisites, prioritize weak areas, and avoid overloading your schedule.">
        <form onSubmit={handleGenerate} className="space-y-4">
          <div>
            <Label htmlFor="lp-goal">Learning Goal</Label>
            <Input id="lp-goal" required value={goal} onChange={(e) => setGoal(e.target.value)} placeholder="e.g. Learn Python Programming for backend & AI" />
          </div>
          <div>
            <Label htmlFor="lp-course">Course / Curriculum</Label>
            <SelectField id="lp-course" value={courseId} onChange={(e) => setCourseId(e.target.value)}>
              <option value="">Auto-match from my goal</option>
              {courses.map((c) => (
                <option key={c.id} value={c.id}>{c.subject_name} — {c.title}</option>
              ))}
            </SelectField>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <Label htmlFor="lp-hrs">Weekly Hours</Label>
              <Input id="lp-hrs" type="number" min={1} max={60} step={0.5} value={weeklyHours} onChange={(e) => setWeeklyHours(Number(e.target.value))} />
            </div>
            <div>
              <Label htmlFor="lp-date">Target Date (optional)</Label>
              <Input id="lp-date" type="date" value={targetDate} onChange={(e) => setTargetDate(e.target.value)} />
            </div>
          </div>
          <Button type="submit" className="w-full" disabled={creating}>
            {creating ? "Generating Roadmap…" : "Generate Learning Path"}
          </Button>
        </form>
      </Modal>
    </div>
  );
}

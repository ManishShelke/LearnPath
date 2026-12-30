"use client";

import React, { useEffect, useState } from "react";
import { Calendar, CheckCircle2, Circle, Plus, Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardTitle } from "@/components/ui/card";
import { Input, Label, SelectField } from "@/components/ui/input";
import { EmptyState, Skeleton } from "@/components/ui/progress";
import { useToast } from "@/hooks/useToast";
import { api } from "@/lib/api";
import { cn, formatDateTime, prettyLabel } from "@/lib/utils";
import type { TaskItem } from "@/types";

export default function SchedulePage() {
  const toast = useToast();
  const [tasks, setTasks] = useState<TaskItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [title, setTitle] = useState("");
  const [taskType, setTaskType] = useState("learn");
  const [minutes, setMinutes] = useState(45);
  const [scheduledAt, setScheduledAt] = useState("");

  const load = async () => {
    try {
      setTasks(await api.get<TaskItem[]>("/api/learning-tasks"));
    } catch {
      toast.error("Failed to load study schedule");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleAdd = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) return;
    try {
      await api.post("/api/learning-tasks", {
        title: title.trim(),
        task_type: taskType,
        estimated_minutes: Number(minutes) || 45,
        scheduled_at: scheduledAt ? new Date(scheduledAt).toISOString() : undefined,
      });
      setTitle("");
      setScheduledAt("");
      toast.success("Study task added");
      await load();
    } catch (err) {
      toast.error("Could not add task", err instanceof Error ? err.message : undefined);
    }
  };

  const toggle = async (tk: TaskItem) => {
    try {
      if (tk.status === "completed") await api.patch(`/api/learning-tasks/${tk.id}`, { status: "pending" });
      else await api.post(`/api/learning-tasks/${tk.id}/complete`);
      await load();
    } catch {
      toast.error("Failed to update task");
    }
  };

  const reschedule = async (tk: TaskItem, val: string) => {
    if (!val) return;
    try {
      await api.patch(`/api/learning-tasks/${tk.id}`, { scheduled_at: new Date(val).toISOString() });
      toast.success("Task rescheduled");
      await load();
    } catch {
      toast.error("Could not reschedule");
    }
  };

  const remove = async (id: number) => {
    try {
      await api.del(`/api/learning-tasks/${id}`);
      setTasks((prev) => prev.filter((t) => t.id !== id));
    } catch {
      toast.error("Failed to delete task");
    }
  };

  if (loading) return <Skeleton className="h-80 w-full" />;

  return (
    <div className="space-y-6">
      <div className="electric-grid-bg rounded-[28px] border border-[#0039CC] p-6 sm:p-8 text-white space-y-2">
        <Badge variant="onElectric"><Calendar className="h-3.5 w-3.5" />Study Planner</Badge>
        <h1 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold">
          Balance your weekly study schedule
        </h1>
        <p className="text-sm text-white/85">Add personal study goals, reschedule sessions manually, and avoid burning out.</p>
      </div>

      <Card>
        <CardTitle className="mb-4">Add Study Task</CardTitle>
        <form onSubmit={handleAdd} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 items-end">
          <div className="lg:col-span-2">
            <Label htmlFor="st-title">Task Title</Label>
            <Input id="st-title" required placeholder="e.g. Revise SQL LEFT vs INNER JOIN" value={title} onChange={(e) => setTitle(e.target.value)} />
          </div>
          <div>
            <Label htmlFor="st-type">Type</Label>
            <SelectField id="st-type" value={taskType} onChange={(e) => setTaskType(e.target.value)}>
              <option value="learn">Learn</option>
              <option value="practice">Practice</option>
              <option value="quiz">Quiz</option>
              <option value="revision">Revision</option>
              <option value="project">Project</option>
              <option value="custom">Custom</option>
            </SelectField>
          </div>
          <div>
            <Label htmlFor="st-date">Schedule Time</Label>
            <Input id="st-date" type="datetime-local" value={scheduledAt} onChange={(e) => setScheduledAt(e.target.value)} />
          </div>
          <div className="flex gap-2">
            <Input type="number" min={5} max={480} aria-label="Estimated minutes" className="w-20" value={minutes} onChange={(e) => setMinutes(Number(e.target.value))} />
            <Button type="submit" className="flex-1"><Plus className="h-4 w-4" />Add</Button>
          </div>
        </form>
      </Card>

      {tasks.length === 0 ? (
        <EmptyState
          icon={<Calendar className="h-6 w-6" />}
          title="Your planner is clear"
          description="Add a study task above or generate a personalized Learning Path to auto-populate your schedule."
        />
      ) : (
        <Card className="divide-y divide-[#E9E7DD] p-2 sm:p-4">
          {tasks.map((tk) => (
            <div key={tk.id} className="flex flex-col sm:flex-row sm:items-center gap-3 p-3">
              <button type="button" onClick={() => toggle(tk)} className="shrink-0 self-start sm:self-center cursor-pointer">
                {tk.status === "completed" ? (
                  <CheckCircle2 className="h-5 w-5 text-[#16845B]" />
                ) : (
                  <Circle className="h-5 w-5 text-[#C8C3B2] hover:text-[#0047FF]" />
                )}
              </button>
              <div className="flex-1 min-w-0">
                <div className="flex flex-wrap items-center gap-1.5 mb-0.5">
                  <Badge variant="electric">{prettyLabel(tk.task_type)}</Badge>
                  <Badge variant="cream">{tk.estimated_minutes} min</Badge>
                </div>
                <p className={cn("text-sm font-bold", tk.status === "completed" ? "line-through text-[#747B8B]" : "text-[#15213D]")}>
                  {tk.title}
                </p>
                <p className="text-xs text-[#747B8B]">{formatDateTime(tk.scheduled_at)}</p>
              </div>
              <div className="flex items-center gap-2">
                <input
                  type="datetime-local"
                  aria-label={`Reschedule ${tk.title}`}
                  onChange={(e) => reschedule(tk, e.target.value)}
                  className="rounded-xl border border-[#E9E7DD] bg-[#FFF8E7] px-2.5 py-1.5 text-[11px] text-[#15213D]"
                />
                <Button variant="ghost" size="icon" aria-label="Delete task" onClick={() => remove(tk.id)}>
                  <Trash2 className="h-4 w-4 text-[#D94848]" />
                </Button>
              </div>
            </div>
          ))}
        </Card>
      )}
    </div>
  );
}

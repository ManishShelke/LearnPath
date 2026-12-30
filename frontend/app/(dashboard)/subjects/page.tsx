"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { BookOpen, Plus, Upload } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Skeleton } from "@/components/ui/progress";
import { useToast } from "@/hooks/useToast";
import { api } from "@/lib/api";
import { prettyLabel, statusColor } from "@/lib/utils";
import type { CourseItem, SubjectItem } from "@/types";

interface ParsedSyllabus {
  subject_name: string;
  course_title: string;
  modules: Array<{ title: string; topics: string[]; learning_objectives: string[] }>;
  format_note: string;
}

export default function SubjectsPage() {
  const toast = useToast();
  const [subjects, setSubjects] = useState<SubjectItem[]>([]);
  const [courses, setCourses] = useState<CourseItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [openAdd, setOpenAdd] = useState(false);
  const [subjName, setSubjName] = useState("");
  const [subjDesc, setSubjDesc] = useState("");

  const [syllabusPreview, setSyllabusPreview] = useState<ParsedSyllabus | null>(null);
  const [uploadingSyl, setUploadingSyl] = useState(false);
  const [confirmingSyl, setConfirmingSyl] = useState(false);

  const load = async () => {
    try {
      const [s, c] = await Promise.all([
        api.get<SubjectItem[]>("/api/subjects"),
        api.get<CourseItem[]>("/api/courses"),
      ]);
      setSubjects(s);
      setCourses(c);
    } catch {
      toast.error("Failed to load subjects");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleCreateSubject = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/api/subjects", { name: subjName, description: subjDesc, category: "Custom" });
      setSubjName("");
      setSubjDesc("");
      setOpenAdd(false);
      toast.success("Subject created");
      await load();
    } catch (err) {
      toast.error("Could not create subject", err instanceof Error ? err.message : undefined);
    }
  };

  const handleEnroll = async (courseId: number) => {
    try {
      await api.post(`/api/courses/${courseId}/enroll`);
      toast.success("Enrolled in course");
      await load();
    } catch {
      toast.error("Enrollment failed");
    }
  };

  const handleSyllabusFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploadingSyl(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const parsed = await api.post<ParsedSyllabus>("/api/syllabus/import", fd);
      setSyllabusPreview(parsed);
      toast.success("Syllabus parsed!", "Review and edit topics before saving.");
    } catch (err) {
      toast.error("Could not parse syllabus", err instanceof Error ? err.message : undefined);
    } finally {
      setUploadingSyl(false);
      e.target.value = "";
    }
  };

  const handleConfirmSyllabus = async () => {
    if (!syllabusPreview) return;
    setConfirmingSyl(true);
    try {
      await api.post("/api/syllabus/confirm", {
        subject_name: syllabusPreview.subject_name,
        course_title: syllabusPreview.course_title,
        difficulty: "beginner",
        modules: syllabusPreview.modules,
      });
      setSyllabusPreview(null);
      toast.success("Syllabus imported into your library!");
      await load();
    } catch (err) {
      toast.error("Could not save syllabus", err instanceof Error ? err.message : undefined);
    } finally {
      setConfirmingSyl(false);
    }
  };

  if (loading) return <Skeleton className="h-80 w-full" />;

  return (
    <div className="space-y-6">
      <div className="electric-grid-bg rounded-[28px] border border-[#0039CC] p-6 sm:p-8 text-white flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-2">
          <Badge variant="onElectric"><BookOpen className="h-3.5 w-3.5" />Subjects &amp; Courses</Badge>
          <h1 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold">
            Your Learning Library
          </h1>
          <p className="text-sm text-white/85">Explore built-in curricula, create custom subjects, or import any PDF/DOCX/TXT syllabus.</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <label className="cursor-pointer">
            <input type="file" accept=".pdf,.docx,.txt" className="hidden" onChange={handleSyllabusFile} />
            <span className="inline-flex h-10.5 items-center gap-2 rounded-full bg-[#FFF8E7] px-5 text-sm font-bold text-[#0047FF] hover:bg-white transition-colors">
              <Upload className="h-4 w-4" />
              {uploadingSyl ? "Parsing…" : "Import Syllabus"}
            </span>
          </label>
          <Button variant="outlineWhite" onClick={() => setOpenAdd(true)}>
            <Plus className="h-4 w-4" />
            Add Subject
          </Button>
        </div>
      </div>

      {/* Syllabus Review Modal / Card */}
      {syllabusPreview && (
        <Card className="border-[#0047FF] space-y-4">
          <CardHeader>
            <div>
              <Badge variant="electric">Review Parsed Syllabus</Badge>
              <CardTitle className="mt-1">Edit before adding to your library</CardTitle>
              <CardDescription>{syllabusPreview.format_note}</CardDescription>
            </div>
          </CardHeader>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <Label>Subject Name</Label>
              <Input value={syllabusPreview.subject_name} onChange={(e) => setSyllabusPreview({ ...syllabusPreview, subject_name: e.target.value })} />
            </div>
            <div>
              <Label>Course Title</Label>
              <Input value={syllabusPreview.course_title} onChange={(e) => setSyllabusPreview({ ...syllabusPreview, course_title: e.target.value })} />
            </div>
          </div>
          <div className="space-y-3">
            {syllabusPreview.modules.map((mod, idx) => (
              <div key={idx} className="rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7] p-4 space-y-2">
                <Input
                  value={mod.title}
                  onChange={(e) => {
                    const mods = [...syllabusPreview.modules];
                    mods[idx] = { ...mod, title: e.target.value };
                    setSyllabusPreview({ ...syllabusPreview, modules: mods });
                  }}
                />
                <Input
                  value={mod.topics.join(", ")}
                  onChange={(e) => {
                    const mods = [...syllabusPreview.modules];
                    mods[idx] = { ...mod, topics: e.target.value.split(",").map((s) => s.trim()).filter(Boolean) };
                    setSyllabusPreview({ ...syllabusPreview, modules: mods });
                  }}
                  placeholder="Comma-separated topics"
                />
              </div>
            ))}
          </div>
          <div className="flex gap-2">
            <Button onClick={handleConfirmSyllabus} disabled={confirmingSyl}>
              {confirmingSyl ? "Saving…" : "Save Imported Course"}
            </Button>
            <Button variant="secondary" onClick={() => setSyllabusPreview(null)}>Cancel</Button>
          </div>
        </Card>
      )}

      {/* Subjects Overview Chips */}
      <div className="flex flex-wrap gap-2">
        {subjects.map((s) => (
          <Badge key={s.id} variant={s.is_custom ? "electric" : "cream"} className="px-3.5 py-1.5 text-xs">
            {s.name} · {s.topic_count} topic(s)
          </Badge>
        ))}
      </div>

      {/* Courses List */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {courses.map((c) => (
          <Card key={c.id} className="space-y-4">
            <CardHeader className="mb-2">
              <div className="space-y-1.5">
                <div className="flex flex-wrap gap-1.5">
                  <Badge variant="electric">{c.subject_name}</Badge>
                  <Badge variant="cream" className="capitalize">{c.difficulty}</Badge>
                  <Badge variant="muted">{c.estimated_hours}h</Badge>
                </div>
                <CardTitle>{c.title}</CardTitle>
                <CardDescription className="text-xs">{c.description}</CardDescription>
              </div>
              <Button size="sm" variant={c.enrolled ? "soft" : "primary"} onClick={() => handleEnroll(c.id)}>
                {c.enrolled ? "Enrolled" : "Enroll"}
              </Button>
            </CardHeader>

            <div className="space-y-1.5 border-t border-[#E9E7DD] pt-3">
              {c.topics.map((t) => (
                <div key={t.id} className="flex items-center justify-between gap-2 text-xs py-1">
                  <span className="font-medium text-[#15213D] truncate">{t.title}</span>
                  <div className="flex items-center gap-2 shrink-0">
                    <Badge variant={statusColor(t.mastery_status)}>{prettyLabel(t.mastery_status)}</Badge>
                    <Link href={`/quizzes?topic=${t.id}`} className="text-[#0047FF] font-semibold hover:underline">
                      Quiz
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          </Card>
        ))}
      </div>

      <Modal open={openAdd} onClose={() => setOpenAdd(false)} title="Create Custom Subject">
        <form onSubmit={handleCreateSubject} className="space-y-4">
          <div>
            <Label htmlFor="cs-name">Subject Name</Label>
            <Input id="cs-name" required value={subjName} onChange={(e) => setSubjName(e.target.value)} placeholder="e.g. Discrete Mathematics" />
          </div>
          <div>
            <Label htmlFor="cs-desc">Description</Label>
            <Input id="cs-desc" value={subjDesc} onChange={(e) => setSubjDesc(e.target.value)} placeholder="Optional short summary" />
          </div>
          <Button type="submit" className="w-full">Create Subject</Button>
        </form>
      </Modal>
    </div>
  );
}

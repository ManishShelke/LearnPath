"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Bot, FileText, Plus, Trash2, Upload } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { Input, Label, Textarea } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/progress";
import { useToast } from "@/hooks/useToast";
import { api } from "@/lib/api";
import { formatShortDate, prettyLabel, statusColor } from "@/lib/utils";
import type { StudyNoteItem, UploadedDoc } from "@/types";

export default function DocumentsPage() {
  const toast = useToast();
  const [docs, setDocs] = useState<UploadedDoc[]>([]);
  const [notes, setNotes] = useState<StudyNoteItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);

  const [noteTitle, setNoteTitle] = useState("");
  const [noteContent, setNoteContent] = useState("");

  const load = async () => {
    try {
      const [d, n] = await Promise.all([
        api.get<UploadedDoc[]>("/api/documents"),
        api.get<StudyNoteItem[]>("/api/notes"),
      ]);
      setDocs(d);
      setNotes(n);
    } catch {
      toast.error("Failed to load documents");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const doc = await api.post<UploadedDoc>("/api/documents/upload", fd);
      toast.success("Document indexed for RAG!", `${doc.filename} split into ${doc.chunk_count} chunk(s).`);
      await load();
    } catch (err) {
      toast.error("Upload failed", err instanceof Error ? err.message : undefined);
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const deleteDoc = async (id: number) => {
    try {
      await api.del(`/api/documents/${id}`);
      setDocs((prev) => prev.filter((d) => d.id !== id));
      toast.info("Document removed");
    } catch {
      toast.error("Could not delete document");
    }
  };

  const addNote = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!noteTitle.trim()) return;
    try {
      await api.post("/api/notes", { title: noteTitle.trim(), content: noteContent });
      setNoteTitle("");
      setNoteContent("");
      toast.success("Study note saved");
      await load();
    } catch {
      toast.error("Could not save note");
    }
  };

  const deleteNote = async (id: number) => {
    try {
      await api.del(`/api/notes/${id}`);
      setNotes((prev) => prev.filter((n) => n.id !== id));
    } catch {
      toast.error("Failed to delete note");
    }
  };

  if (loading) return <Skeleton className="h-80 w-full" />;

  return (
    <div className="space-y-6">
      <div className="electric-grid-bg rounded-[28px] border border-[#0039CC] p-6 sm:p-8 text-white flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-2">
          <Badge variant="onElectric"><FileText className="h-3.5 w-3.5" />Private RAG Library</Badge>
          <h1 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold">
            Documents &amp; Study Notes
          </h1>
          <p className="text-sm text-white/85">
            Upload PDF, DOCX, PPTX, TXT, or CSV materials. Files stay strictly private and power page-cited AI tutoring.
          </p>
        </div>
        <label className="cursor-pointer shrink-0">
          <input type="file" accept=".pdf,.docx,.pptx,.txt,.csv" className="hidden" onChange={handleUpload} />
          <span className="inline-flex h-11 items-center gap-2 rounded-full bg-[#FFF8E7] px-5 text-sm font-bold text-[#0047FF] hover:bg-white transition-colors">
            <Upload className="h-4 w-4" />
            {uploading ? "Indexing…" : "Upload Material"}
          </span>
        </label>
      </div>

      <section className="space-y-3">
        <h2 className="font-[var(--font-display)] text-lg font-extrabold text-[#15213D]">Uploaded Files ({docs.length})</h2>
        {docs.length === 0 ? (
          <Card className="text-sm text-[#747B8B]">
            No uploaded materials yet. Upload lecture PDFs, slides, or notes above to ground your AI Tutor answers with real citations.
          </Card>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {docs.map((d) => (
              <Card key={d.id} className="flex items-start justify-between gap-3">
                <div className="min-w-0 space-y-1.5">
                  <div className="flex flex-wrap gap-1.5">
                    <Badge variant={statusColor(d.status)}>{prettyLabel(d.status)}</Badge>
                    <Badge variant="cream">{d.file_ext.toUpperCase()}</Badge>
                    <Badge variant="electric">{d.chunk_count} chunk(s)</Badge>
                  </div>
                  <h3 className="font-bold text-sm text-[#15213D] truncate">{d.filename}</h3>
                  <p className="text-xs text-[#747B8B]">
                    {(d.file_size_bytes / 1024).toFixed(1)} KB
                    {d.page_count ? ` · ${d.page_count} page(s)` : ""}
                    {` · Uploaded ${formatShortDate(d.uploaded_at)}`}
                  </p>
                  {d.error_message && <p className="text-xs text-[#D94848]">{d.error_message}</p>}
                  <Link href="/tutor" className="inline-flex items-center gap-1 text-xs font-semibold text-[#0047FF] hover:underline pt-1">
                    <Bot className="h-3.5 w-3.5" />Ask AI Tutor about this file →
                  </Link>
                </div>
                <Button variant="ghost" size="icon" aria-label="Delete document" onClick={() => deleteDoc(d.id)}>
                  <Trash2 className="h-4 w-4 text-[#D94848]" />
                </Button>
              </Card>
            ))}
          </div>
        )}
      </section>

      <section className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        <Card className="lg:col-span-1 space-y-3">
          <CardHeader className="mb-1">
            <div>
              <CardTitle className="text-base">Quick Study Note</CardTitle>
              <CardDescription className="text-xs">Jot down key takeaways &amp; formulas.</CardDescription>
            </div>
          </CardHeader>
          <form onSubmit={addNote} className="space-y-3">
            <div>
              <Label htmlFor="nt-title">Title</Label>
              <Input id="nt-title" required value={noteTitle} onChange={(e) => setNoteTitle(e.target.value)} placeholder="e.g. Polymorphism summary" />
            </div>
            <div>
              <Label htmlFor="nt-body">Content</Label>
              <Textarea id="nt-body" rows={4} value={noteContent} onChange={(e) => setNoteContent(e.target.value)} placeholder="Write your note…" />
            </div>
            <Button type="submit" size="sm" className="w-full"><Plus className="h-4 w-4" />Save Note</Button>
          </form>
        </Card>

        <div className="lg:col-span-2 space-y-3">
          <h2 className="font-[var(--font-display)] text-lg font-extrabold text-[#15213D]">Saved Notes ({notes.length})</h2>
          {notes.length === 0 ? (
            <Card className="text-sm text-[#747B8B]">No personal notes yet.</Card>
          ) : (
            notes.map((n) => (
              <Card key={n.id} className="space-y-1.5">
                <div className="flex items-start justify-between gap-2">
                  <h3 className="font-bold text-sm text-[#15213D]">{n.title}</h3>
                  <Button variant="ghost" size="icon" aria-label="Delete note" onClick={() => deleteNote(n.id)}>
                    <Trash2 className="h-4 w-4 text-[#D94848]" />
                  </Button>
                </div>
                <p className="text-xs text-[#747B8B] whitespace-pre-wrap leading-relaxed">{n.content}</p>
                <p className="text-[11px] text-[#747B8B]">Updated {formatShortDate(n.updated_at)}</p>
              </Card>
            ))
          )}
        </div>
      </section>
    </div>
  );
}

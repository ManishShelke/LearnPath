"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import {
  Bot,
  Copy,
  FileText,
  Plus,
  RefreshCw,
  Send,
  Sparkles,
  Trash2,
} from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { SelectField } from "@/components/ui/input";
import { useToast } from "@/hooks/useToast";
import { api } from "@/lib/api";
import { cn, prettyLabel } from "@/lib/utils";
import type { CourseItem, TutorConversation, TutorMessage, UploadedDoc } from "@/types";

const MODES = [
  { id: "simple", label: "Simple" },
  { id: "step_by_step", label: "Step-by-Step" },
  { id: "practice", label: "Practice" },
  { id: "socratic", label: "Socratic Hints" },
  { id: "revision", label: "Revision Notes" },
  { id: "code", label: "Code Walkthrough" },
];

const SUGGESTED_STARTERS = [
  "Explain OOP polymorphism with a simple analogy",
  "Summarize the main concepts in my uploaded notes",
  "Walk me through avoiding mutable default arguments in Python",
  "Quiz me gently on overfitting vs underfitting",
];

function renderInlineFormatted(text: string): React.ReactNode[] {
  const parts = text.split(/(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g);
  return parts.map((part, i) => {
    if (part.startsWith("**") && part.endsWith("**")) {
      return <strong key={i} className="font-bold text-[#15213D]">{part.slice(2, -2)}</strong>;
    }
    if (part.startsWith("`") && part.endsWith("`")) {
      return <code key={i} className="rounded-md bg-[#EEF3FF] px-1.5 py-0.5 font-[var(--font-mono)] text-xs text-[#0047FF]">{part.slice(1, -1)}</code>;
    }
    if (part.startsWith("*") && part.endsWith("*")) {
      return <em key={i} className="italic">{part.slice(1, -1)}</em>;
    }
    return <React.Fragment key={i}>{part}</React.Fragment>;
  });
}

function FormattedTutorContent({ content }: { content: string }) {
  const lines = content.split("\n");
  return (
    <div className="space-y-1.5 text-sm leading-relaxed">
      {lines.map((line, idx) => {
        const trimmed = line.trim();
        if (!trimmed) return <div key={idx} className="h-1" />;
        if (trimmed.startsWith("### ")) {
          return (
            <h4 key={idx} className="font-[var(--font-display)] text-sm font-extrabold text-[#15213D] pt-1">
              {renderInlineFormatted(trimmed.slice(4))}
            </h4>
          );
        }
        if (trimmed.startsWith("> ")) {
          return (
            <blockquote key={idx} className="rounded-xl border-l-3 border-[#0047FF] bg-[#FFF8E7] px-3 py-2 text-xs text-[#15213D]">
              {renderInlineFormatted(trimmed.slice(2))}
            </blockquote>
          );
        }
        if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
          return (
            <p key={idx} className="pl-3 relative">
              <span className="absolute left-0 top-0 text-[#0047FF] font-bold">•</span>
              {renderInlineFormatted(trimmed.slice(2))}
            </p>
          );
        }
        return <p key={idx}>{renderInlineFormatted(trimmed)}</p>;
      })}
    </div>
  );
}

export default function TutorPage() {
  const toast = useToast();
  const [conversations, setConversations] = useState<TutorConversation[]>([]);
  const [activeConvId, setActiveConvId] = useState<number | null>(null);
  const [messages, setMessages] = useState<TutorMessage[]>([]);
  const [mode, setMode] = useState("simple");
  const [docs, setDocs] = useState<UploadedDoc[]>([]);
  const [selectedDocIds, setSelectedDocIds] = useState<number[]>([]);
  const [topics, setTopics] = useState<Array<{ id: number; title: string }>>([]);
  const [topicId, setTopicId] = useState<string>("");
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [status, setStatus] = useState<{ llm_provider: string; llm_available: boolean } | null>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  const loadSidebar = async () => {
    try {
      const [c, d, courses, st] = await Promise.all([
        api.get<TutorConversation[]>("/api/tutor/conversations"),
        api.get<UploadedDoc[]>("/api/documents"),
        api.get<CourseItem[]>("/api/courses"),
        api.get<{ llm_provider: string; llm_available: boolean }>("/api/tutor/status"),
      ]);
      setConversations(c);
      setDocs(d.filter((x) => x.status === "processed"));
      setTopics(courses.flatMap((cr) => cr.topics.map((t) => ({ id: t.id, title: t.title }))));
      setStatus(st);
    } catch {
      // handled gracefully
    }
  };

  useEffect(() => {
    loadSidebar();
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  const openConversation = async (id: number) => {
    try {
      const conv = await api.get<TutorConversation>(`/api/tutor/conversations/${id}`);
      setActiveConvId(conv.id);
      setMessages(conv.messages);
      setMode(conv.mode);
      setSelectedDocIds(conv.document_ids || []);
      setTopicId(conv.topic_id ? String(conv.topic_id) : "");
    } catch (err) {
      toast.error("Could not load conversation", err instanceof Error ? err.message : undefined);
    }
  };

  const handleNewChat = () => {
    setActiveConvId(null);
    setMessages([]);
  };

  const handleDeleteConv = async (id: number) => {
    try {
      await api.del(`/api/tutor/conversations/${id}`);
      setConversations((prev) => prev.filter((c) => c.id !== id));
      if (activeConvId === id) handleNewChat();
      toast.info("Conversation deleted");
    } catch {
      toast.error("Failed to delete conversation");
    }
  };

  const sendMessage = async (textToSend?: string) => {
    const content = (textToSend ?? input).trim();
    if (!content || sending) return;
    setSending(true);
    setInput("");
    try {
      const res = await api.post<{
        conversation_id: number;
        title: string;
        user_message: TutorMessage;
        assistant_message: TutorMessage;
      }>("/api/tutor/chat", {
        message: content,
        conversation_id: activeConvId || undefined,
        mode,
        document_ids: selectedDocIds,
        topic_id: topicId ? Number(topicId) : undefined,
      });
      setActiveConvId(res.conversation_id);
      setMessages((prev) => [...prev, res.user_message, res.assistant_message]);
      loadSidebar();
    } catch (err) {
      toast.error("Tutor reply failed", err instanceof Error ? err.message : undefined);
      setInput(content);
    } finally {
      setSending(false);
    }
  };

  const toggleDoc = (id: number) => {
    setSelectedDocIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleCopy = async (txt: string) => {
    try {
      await navigator.clipboard.writeText(txt);
      toast.success("Copied response");
    } catch {
      toast.error("Could not copy text");
    }
  };

  return (
    <div className="grid grid-cols-1 lg:grid-cols-12 gap-5 items-start">
      {/* Left History & Grounding Controls */}
      <aside className="lg:col-span-3 space-y-4">
        <div className="lp-card p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-[var(--font-display)] text-sm font-bold text-[#15213D]">
              Study Sessions
            </h2>
            <Button size="sm" variant="soft" onClick={handleNewChat}>
              <Plus className="h-3.5 w-3.5" />
              New
            </Button>
          </div>
          <div className="space-y-1.5 max-h-56 overflow-y-auto pr-1">
            {conversations.length === 0 ? (
              <p className="text-xs text-[#747B8B] py-2">No previous chats yet.</p>
            ) : (
              conversations.map((c) => (
                <div
                  key={c.id}
                  className={cn(
                    "group flex items-center justify-between gap-2 rounded-xl px-3 py-2 text-xs transition-colors cursor-pointer",
                    activeConvId === c.id
                      ? "bg-[#EEF3FF] text-[#0047FF] font-semibold"
                      : "hover:bg-[#FFF8E7] text-[#15213D]"
                  )}
                  onClick={() => openConversation(c.id)}
                >
                  <span className="truncate">{c.title}</span>
                  <button
                    type="button"
                    aria-label="Delete conversation"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDeleteConv(c.id);
                    }}
                    className="opacity-60 hover:opacity-100 hover:text-[#D94848]"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="lp-card p-4 space-y-3">
          <div className="flex items-center justify-between">
            <h3 className="text-xs font-bold uppercase tracking-wide text-[#15213D]">
              Context &amp; RAG Sources
            </h3>
            <Link href="/documents" className="text-[11px] font-semibold text-[#0047FF] hover:underline">
              Upload →
            </Link>
          </div>

          <div>
            <label htmlFor="tutor-topic" className="text-[11px] font-semibold text-[#747B8B] block mb-1">
              Curriculum Topic (optional)
            </label>
            <SelectField id="tutor-topic" value={topicId} onChange={(e) => setTopicId(e.target.value)} className="h-9.5 text-xs">
              <option value="">Auto / None</option>
              {topics.map((t) => (
                <option key={t.id} value={t.id}>{t.title}</option>
              ))}
            </SelectField>
          </div>

          <div className="space-y-1.5">
            <p className="text-[11px] font-semibold text-[#747B8B]">Ground answers in documents:</p>
            {docs.length === 0 ? (
              <p className="text-[11px] text-[#747B8B]">
                No processed uploads yet. Upload PDF/DOCX/PPTX/TXT notes for page-cited RAG tutoring.
              </p>
            ) : (
              docs.map((d) => {
                const checked = selectedDocIds.includes(d.id);
                return (
                  <label
                    key={d.id}
                    className={cn(
                      "flex items-center gap-2 rounded-xl border px-2.5 py-2 text-xs cursor-pointer transition-colors",
                      checked ? "border-[#0047FF] bg-[#EEF3FF]" : "border-[#E9E7DD] bg-white"
                    )}
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleDoc(d.id)}
                      className="accent-[#0047FF]"
                    />
                    <FileText className="h-3.5 w-3.5 text-[#0047FF] shrink-0" />
                    <span className="truncate text-[#15213D]">{d.filename}</span>
                  </label>
                );
              })
            )}
          </div>
        </div>
      </aside>

      {/* Main Chat Panel */}
      <section className="lg:col-span-9 lp-card flex flex-col min-h-[72vh] overflow-hidden p-0">
        {/* Header & Modes */}
        <div className="border-b border-[#E9E7DD] p-4 sm:p-5 space-y-3 bg-white">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <span className="flex h-9 w-9 items-center justify-center rounded-2xl bg-[#0047FF] text-white">
                <Bot className="h-5 w-5" />
              </span>
              <div>
                <h1 className="font-[var(--font-display)] text-lg font-extrabold text-[#15213D]">
                  LearnPath AI Tutor
                </h1>
                <p className="text-[11px] text-[#747B8B]">
                  {status?.llm_available
                    ? `LLM adapter active (${status.llm_provider})`
                    : "Local RAG retrieval-grounded mode active (no LLM API key required)"}
                </p>
              </div>
            </div>
            <Badge variant={selectedDocIds.length > 0 ? "success" : "cream"}>
              {selectedDocIds.length > 0
                ? `${selectedDocIds.length} doc(s) attached`
                : "General / Curriculum mode"}
            </Badge>
          </div>

          <div className="flex flex-wrap gap-1.5">
            {MODES.map((m) => (
              <button
                key={m.id}
                type="button"
                onClick={() => setMode(m.id)}
                className={cn(
                  "rounded-full border px-3 py-1.5 text-[11px] font-semibold transition-all cursor-pointer",
                  mode === m.id
                    ? "border-[#0047FF] bg-[#0047FF] text-white"
                    : "border-[#E9E7DD] bg-[#FFF8E7] text-[#15213D] hover:border-[#0047FF]/45"
                )}
              >
                {m.label}
              </button>
            ))}
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 sm:p-6 space-y-4 bg-[#FFF8E7]/45">
          {messages.length === 0 ? (
            <div className="py-10 text-center space-y-5">
              <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-3xl bg-[#EEF3FF] text-[#0047FF]">
                <Sparkles className="h-7 w-7" />
              </div>
              <div className="space-y-1.5">
                <h2 className="font-[var(--font-display)] text-xl font-extrabold text-[#15213D]">
                  What concept should we unpack today?
                </h2>
                <p className="text-sm text-[#747B8B] max-w-md mx-auto">
                  Switch modes anytime—from Socratic hints to line-by-line code walkthroughs.
                </p>
              </div>
              <div className="flex flex-wrap justify-center gap-2 max-w-2xl mx-auto">
                {SUGGESTED_STARTERS.map((q) => (
                  <button
                    key={q}
                    type="button"
                    onClick={() => sendMessage(q)}
                    className="rounded-full border border-[#E9E7DD] bg-white px-4 py-2 text-xs font-medium text-[#15213D] hover:border-[#0047FF] hover:text-[#0047FF] transition-colors cursor-pointer"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            messages.map((msg) => (
              <div
                key={msg.id}
                className={cn("flex flex-col gap-2", msg.role === "user" ? "items-end" : "items-start")}
              >
                <div
                  className={cn(
                    "max-w-[90%] sm:max-w-[78%] rounded-3xl px-5 py-3.5 text-sm leading-relaxed whitespace-pre-wrap",
                    msg.role === "user"
                      ? "bg-[#0047FF] text-white"
                      : "bg-white border border-[#E9E7DD] text-[#15213D] shadow-xs"
                  )}
                >
                  {msg.role === "assistant" && (
                    <div className="mb-2 flex flex-wrap items-center gap-1.5">
                      <Badge
                        variant={
                          msg.knowledge_basis === "document_grounded"
                            ? "success"
                            : msg.knowledge_basis === "general_ai"
                              ? "electric"
                              : "warning"
                        }
                      >
                        {prettyLabel(msg.knowledge_basis)}
                      </Badge>
                      <Badge variant="cream">{prettyLabel(msg.mode)}</Badge>
                    </div>
                  )}
                  {msg.role === "assistant" ? (
                    <FormattedTutorContent content={msg.content} />
                  ) : (
                    <div className="whitespace-pre-wrap">{msg.content}</div>
                  )}

                  {msg.source_references?.length > 0 && (
                    <div className="mt-3 pt-3 border-t border-[#E9E7DD] space-y-1.5">
                      <p className="text-[11px] font-bold text-[#15213D]">
                        Verified Citations from Your Uploads
                      </p>
                      {msg.source_references.map((ref) => (
                        <div
                          key={`${ref.document_id}-${ref.index}`}
                          className="rounded-xl bg-[#FFF8E7] border border-[#E9E7DD] px-3 py-2 text-[11px] text-[#15213D]"
                        >
                          <span className="font-bold text-[#0047FF]">[{ref.index}]</span>{" "}
                          <strong>{ref.document_name}</strong>
                          {ref.page_number ? ` · Page ${ref.page_number}` : ""}
                          {ref.section_title ? ` · ${ref.section_title}` : ""}
                          <span className="text-[#747B8B]"> (rel {ref.relevance_score})</span>
                          <p className="mt-0.5 text-[#747B8B] line-clamp-2">{ref.excerpt}</p>
                        </div>
                      ))}
                    </div>
                  )}

                  {msg.role === "assistant" && (
                    <div className="mt-3 flex flex-wrap items-center gap-2">
                      <button
                        type="button"
                        onClick={() => handleCopy(msg.content)}
                        className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#747B8B] hover:text-[#0047FF] cursor-pointer"
                      >
                        <Copy className="h-3.5 w-3.5" />
                        Copy
                      </button>
                      <button
                        type="button"
                        onClick={() => {
                          const prevUser = [...messages].reverse().find((m) => m.role === "user");
                          if (prevUser) sendMessage(prevUser.content);
                        }}
                        className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#747B8B] hover:text-[#0047FF] cursor-pointer"
                      >
                        <RefreshCw className="h-3.5 w-3.5" />
                        Regenerate
                      </button>
                    </div>
                  )}
                </div>

                {msg.role === "assistant" && msg.suggested_followups?.length > 0 && (
                  <div className="flex flex-wrap gap-1.5 max-w-[85%]">
                    {msg.suggested_followups.map((fu) => (
                      <button
                        key={fu}
                        type="button"
                        onClick={() => sendMessage(fu)}
                        className="rounded-full border border-[#E9E7DD] bg-white px-3 py-1 text-[11px] font-medium text-[#15213D] hover:border-[#0047FF] hover:text-[#0047FF] cursor-pointer"
                      >
                        {fu}
                      </button>
                    ))}
                  </div>
                )}
              </div>
            ))
          )}
          {sending && (
            <div className="flex items-center gap-2 text-xs text-[#747B8B] bg-white border border-[#E9E7DD] rounded-2xl px-4 py-3 w-fit">
              <div className="h-3.5 w-3.5 animate-spin rounded-full border-2 border-[#0047FF]/25 border-t-[#0047FF]" />
              Thinking and checking citations…
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        {/* Input */}
        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="border-t border-[#E9E7DD] bg-white p-3 sm:p-4 flex items-end gap-2.5"
        >
          <textarea
            rows={2}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                sendMessage();
              }
            }}
            placeholder="Ask a question, paste code to debug, or query your uploaded notes…"
            aria-label="Ask the AI Tutor"
            className="flex-1 resize-none rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7]/50 px-4 py-2.5 text-sm text-[#15213D] focus:border-[#0047FF] focus:bg-white focus:outline-none focus:ring-2 focus:ring-[#0047FF]/15"
          />
          <Button type="submit" size="icon" disabled={sending || !input.trim()} aria-label="Send message" className="h-11 w-11 shrink-0">
            <Send className="h-4.5 w-4.5" />
          </Button>
        </form>
      </section>
    </div>
  );
}

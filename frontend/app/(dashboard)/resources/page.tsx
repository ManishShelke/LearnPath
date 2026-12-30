"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { Bookmark, BookmarkCheck, ExternalLink, Globe, Search } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Input, SelectField } from "@/components/ui/input";
import { EmptyState, Skeleton } from "@/components/ui/progress";
import { useToast } from "@/hooks/useToast";
import { api } from "@/lib/api";
import { formatShortDate, prettyLabel, statusColor } from "@/lib/utils";
import type { ResourceItem } from "@/types";

function ResourcesPageInner() {
  const params = useSearchParams();
  const toast = useToast();
  const [query, setQuery] = useState(params.get("q") || "");
  const [resourceType, setResourceType] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [freeOnly, setFreeOnly] = useState(false);
  const [savedOnly, setSavedOnly] = useState(false);
  const [items, setItems] = useState<ResourceItem[]>([]);
  const [metaNote, setMetaNote] = useState("");
  const [loading, setLoading] = useState(true);
  const [searching, setSearching] = useState(false);

  const loadCatalog = async () => {
    setLoading(true);
    try {
      const qs = new URLSearchParams();
      if (query.trim()) qs.set("q", query.trim());
      if (resourceType) qs.set("resource_type", resourceType);
      if (difficulty) qs.set("difficulty", difficulty);
      if (freeOnly) qs.set("free_only", "true");
      if (savedOnly) qs.set("saved_only", "true");
      const list = await api.get<ResourceItem[]>(`/api/resources?${qs.toString()}`);
      setItems(list);
    } catch {
      toast.error("Could not load resources");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadCatalog();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [resourceType, difficulty, freeOnly, savedOnly]);

  const handleLiveSearch = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!query.trim()) {
      loadCatalog();
      return;
    }
    setSearching(true);
    setMetaNote("");
    try {
      const res = await api.post<{
        items: ResourceItem[];
        sources_queried: string[];
        live_discovered_count: number;
        verification_note: string;
      }>("/api/resources/search", {
        query: query.trim(),
        resource_type: resourceType || undefined,
        difficulty: difficulty || undefined,
        include_live_web: true,
        max_results: 18,
      });
      setItems(res.items);
      setMetaNote(
        `Queried ${res.sources_queried.join(", ")} · ${res.live_discovered_count} live record(s) fetched. ${res.verification_note}`
      );
      toast.success("Discovery complete", `Showing ${res.items.length} ranked resource(s).`);
    } catch (err) {
      toast.error("Resource search failed", err instanceof Error ? err.message : undefined);
    } finally {
      setSearching(false);
    }
  };

  const toggleSave = async (mat: ResourceItem) => {
    try {
      if (mat.is_saved) {
        await api.del(`/api/resources/save/${mat.id}`);
      } else {
        await api.post("/api/resources/save", { material_id: mat.id });
      }
      setItems((prev) =>
        prev.map((x) => (x.id === mat.id ? { ...x, is_saved: !mat.is_saved } : x))
      );
    } catch {
      toast.error("Could not update bookmark");
    }
  };

  return (
    <div className="space-y-6">
      <div className="electric-grid-bg rounded-[28px] border border-[#0039CC] p-6 sm:p-8 text-white space-y-2">
        <Badge variant="onElectric">
          <Globe className="h-3.5 w-3.5" />
          Educational Resource Discovery
        </Badge>
        <h1 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold">
          Discover verified learning materials
        </h1>
        <p className="text-sm text-white/85 max-w-2xl">
          Searches live open educational APIs (OpenAlex, arXiv, Wikipedia, Open Library) plus curated official docs—always preserving original links and retrieval timestamps.
        </p>
      </div>

      <form onSubmit={handleLiveSearch} className="lp-card p-5 space-y-4">
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="pointer-events-none absolute left-4 top-1/2 -translate-y-1/2 h-4 w-4 text-[#747B8B]" />
            <Input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search live e.g. 'Python OOP', 'gradient descent', 'SQL joins'…"
              className="pl-11"
            />
          </div>
          <Button type="submit" disabled={searching} className="shrink-0">
            {searching ? "Searching Live APIs…" : "Discover Resources"}
          </Button>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <SelectField value={resourceType} onChange={(e) => setResourceType(e.target.value)} className="w-40 h-9.5 text-xs">
            <option value="">All Formats</option>
            <option value="documentation">Documentation</option>
            <option value="article">Article</option>
            <option value="course">Course</option>
            <option value="video">Video</option>
            <option value="pdf">PDF</option>
            <option value="paper">Paper</option>
            <option value="quiz">Quiz</option>
          </SelectField>

          <SelectField value={difficulty} onChange={(e) => setDifficulty(e.target.value)} className="w-40 h-9.5 text-xs">
            <option value="">All Difficulties</option>
            <option value="beginner">Beginner</option>
            <option value="intermediate">Intermediate</option>
            <option value="advanced">Advanced</option>
          </SelectField>

          <button
            type="button"
            onClick={() => setFreeOnly((v) => !v)}
            className={`rounded-full border px-3.5 py-1.5 text-xs font-semibold cursor-pointer ${
              freeOnly ? "border-[#16845B] bg-[#E8F5EF] text-[#16845B]" : "border-[#E9E7DD] bg-white text-[#747B8B]"
            }`}
          >
            Free Only
          </button>

          <button
            type="button"
            onClick={() => setSavedOnly((v) => !v)}
            className={`rounded-full border px-3.5 py-1.5 text-xs font-semibold cursor-pointer ${
              savedOnly ? "border-[#0047FF] bg-[#EEF3FF] text-[#0047FF]" : "border-[#E9E7DD] bg-white text-[#747B8B]"
            }`}
          >
            Saved Only
          </button>
        </div>

        {metaNote && (
          <p className="text-[11px] text-[#747B8B] bg-[#FFF8E7] border border-[#E9E7DD] rounded-xl px-3.5 py-2 leading-relaxed">
            {metaNote}
          </p>
        )}
      </form>

      {loading ? (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {Array.from({ length: 6 }).map((_, i) => <Skeleton key={i} className="h-52 w-full" />)}
        </div>
      ) : items.length === 0 ? (
        <EmptyState
          icon={<Globe className="h-6 w-6" />}
          title="No matching resources found"
          description="Try a broader keyword or run a live web discovery search above."
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {items.map((mat) => (
            <div key={mat.id} className="lp-card-interactive p-5 flex flex-col justify-between gap-4">
              <div className="space-y-2.5">
                <div className="flex flex-wrap items-center gap-1.5">
                  <Badge variant="electric" className="capitalize">{mat.resource_type}</Badge>
                  <Badge variant="cream" className="capitalize">{mat.difficulty}</Badge>
                  <Badge variant={statusColor(mat.verification_status)}>
                    {prettyLabel(mat.verification_status)}
                  </Badge>
                </div>

                <h3 className="font-[var(--font-display)] text-base font-bold text-[#15213D] line-clamp-2">
                  {mat.title}
                </h3>
                <p className="text-xs text-[#747B8B] line-clamp-3 leading-relaxed">
                  {mat.description}
                </p>

                <div className="text-[11px] text-[#747B8B] space-y-0.5">
                  <p>
                    <strong className="text-[#15213D]">{mat.source_name}</strong>
                    {mat.estimated_minutes ? ` · ~${mat.estimated_minutes} min` : ""}
                    {mat.is_free ? " · Free" : ""}
                  </p>
                  <p>Retrieved {formatShortDate(mat.retrieved_at)}</p>
                  {mat.rank_reason && <p className="text-[#0047FF] font-medium">{mat.rank_reason}</p>}
                </div>
              </div>

              <div className="flex items-center gap-2 pt-2 border-t border-[#E9E7DD]">
                <a href={mat.source_url} target="_blank" rel="noopener noreferrer" className="flex-1">
                  <Button size="sm" className="w-full">
                    View Resource
                    <ExternalLink className="h-3.5 w-3.5" />
                  </Button>
                </a>
                <Button
                  type="button"
                  variant={mat.is_saved ? "soft" : "secondary"}
                  size="icon"
                  aria-label={mat.is_saved ? "Unsave resource" : "Save resource"}
                  onClick={() => toggleSave(mat)}
                >
                  {mat.is_saved ? <BookmarkCheck className="h-4 w-4" /> : <Bookmark className="h-4 w-4" />}
                </Button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}

export default function ResourcesPage() {
  return (
    <Suspense fallback={<Skeleton className="h-64 w-full" />}>
      <ResourcesPageInner />
    </Suspense>
  );
}

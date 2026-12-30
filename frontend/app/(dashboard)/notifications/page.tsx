"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Bell, CheckCheck } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { EmptyState, Skeleton } from "@/components/ui/progress";
import { useToast } from "@/hooks/useToast";
import { api } from "@/lib/api";
import { formatDateTime, prettyLabel } from "@/lib/utils";
import type { NotificationItem } from "@/types";

export default function NotificationsPage() {
  const toast = useToast();
  const [items, setItems] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);

  const load = async () => {
    try {
      setItems(await api.get<NotificationItem[]>("/api/notifications"));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, []);

  const markRead = async (id: number) => {
    await api.post(`/api/notifications/${id}/read`);
    setItems((prev) => prev.map((n) => (n.id === id ? { ...n, is_read: true } : n)));
  };

  const markAll = async () => {
    await api.post("/api/notifications/read-all");
    setItems((prev) => prev.map((n) => ({ ...n, is_read: true })));
    toast.success("All notifications marked read");
  };

  if (loading) return <Skeleton className="h-64 w-full" />;

  return (
    <div className="space-y-5 max-w-3xl">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h1 className="font-[var(--font-display)] text-2xl font-extrabold text-[#15213D]">Notifications</h1>
          <p className="text-xs text-[#747B8B]">Gentle updates for quizzes, milestones, and revision queues.</p>
        </div>
        {items.some((n) => !n.is_read) && (
          <Button size="sm" variant="secondary" onClick={markAll}>
            <CheckCheck className="h-4 w-4" />Mark all read
          </Button>
        )}
      </div>

      {items.length === 0 ? (
        <EmptyState icon={<Bell className="h-6 w-6" />} title="All quiet" description="You have no notifications yet." />
      ) : (
        <div className="space-y-3">
          {items.map((n) => (
            <Card key={n.id} className={n.is_read ? "opacity-80" : "border-[#0047FF]/35"}>
              <div className="flex items-start justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <Badge variant={n.is_read ? "muted" : "electric"}>{prettyLabel(n.category)}</Badge>
                    <span className="text-[11px] text-[#747B8B]">{formatDateTime(n.created_at)}</span>
                  </div>
                  <h3 className="font-bold text-sm text-[#15213D]">{n.title}</h3>
                  <p className="text-xs text-[#747B8B]">{n.message}</p>
                  {n.link_url && (
                    <Link href={n.link_url} className="inline-block text-xs font-semibold text-[#0047FF] hover:underline pt-1">
                      Open →
                    </Link>
                  )}
                </div>
                {!n.is_read && (
                  <Button size="sm" variant="ghost" onClick={() => markRead(n.id)}>Mark read</Button>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

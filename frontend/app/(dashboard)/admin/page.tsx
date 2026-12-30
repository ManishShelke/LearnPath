"use client";

import React, { useEffect, useState } from "react";
import { Plus, Shield } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardTitle } from "@/components/ui/card";
import { Input, Label, SelectField } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/progress";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/hooks/useToast";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";

interface AdminOverview {
  usage: Record<string, number>;
  health: Record<string, string>;
  privacy_notice: string;
}

interface AdminUser {
  id: number;
  name: string;
  email: string;
  role: string;
  is_active: boolean;
  created_at: string;
}

interface LogEntry {
  id: number;
  source_url: string;
  source_name: string;
  status: string;
  error_message: string;
  created_at: string;
}

export default function AdminPage() {
  const { user } = useAuth();
  const toast = useToast();
  const [overview, setOverview] = useState<AdminOverview | null>(null);
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [resTitle, setResTitle] = useState("");
  const [resUrl, setResUrl] = useState("");
  const [resSource, setResSource] = useState("Official Docs");
  const [resType, setResType] = useState("documentation");

  const load = async () => {
    try {
      const ov = await api.get<AdminOverview>("/api/admin/overview");
      setOverview(ov);
      const lg = await api.get<LogEntry[]>("/api/admin/ingestion-logs");
      setLogs(lg);
      if (user?.role === "admin") {
        setUsers(await api.get<AdminUser[]>("/api/admin/users"));
      }
    } catch (err) {
      toast.error("Admin access unavailable", err instanceof Error ? err.message : undefined);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const addResource = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/api/admin/resources", {
        title: resTitle,
        source_url: resUrl,
        source_name: resSource,
        resource_type: resType,
      });
      setResTitle("");
      setResUrl("");
      toast.success("Approved resource added");
      await load();
    } catch (err) {
      toast.error("Could not add resource", err instanceof Error ? err.message : undefined);
    }
  };

  const toggleUser = async (id: number) => {
    try {
      await api.patch(`/api/admin/users/${id}/toggle-active`);
      await load();
    } catch (err) {
      toast.error("Action failed", err instanceof Error ? err.message : undefined);
    }
  };

  if (loading) return <Skeleton className="h-80 w-full" />;
  if (!overview) {
    return (
      <Card>
        <p className="text-sm font-semibold text-[#D94848]">
          Administrator or educator permissions are required to view this panel.
        </p>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div className="electric-grid-bg rounded-[28px] border border-[#0039CC] p-6 sm:p-8 text-white space-y-2">
        <Badge variant="onElectric"><Shield className="h-3.5 w-3.5" />Admin &amp; Educator Panel</Badge>
        <h1 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold">
          Platform Health &amp; Resource Management
        </h1>
        <p className="text-xs text-white/85 max-w-2xl">{overview.privacy_notice}</p>
      </div>

      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3.5">
        {Object.entries(overview.usage).map(([k, v]) => (
          <div key={k} className="lp-card p-4">
            <p className="text-[11px] font-semibold uppercase tracking-wide text-[#747B8B]">{k.replace(/_/g, " ")}</p>
            <p className="font-[var(--font-display)] text-2xl font-extrabold text-[#15213D] mt-1">{v}</p>
          </div>
        ))}
      </div>

      <Card className="space-y-2">
        <CardTitle className="text-base">System Health</CardTitle>
        <div className="flex flex-wrap gap-2">
          {Object.entries(overview.health).map(([k, v]) => (
            <Badge key={k} variant="cream">{k}: <strong>{v}</strong></Badge>
          ))}
        </div>
      </Card>

      <Card className="space-y-4">
        <CardTitle className="text-base">Add Approved Educational Resource</CardTitle>
        <form onSubmit={addResource} className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 items-end">
          <div>
            <Label htmlFor="ar-title">Title</Label>
            <Input id="ar-title" required value={resTitle} onChange={(e) => setResTitle(e.target.value)} placeholder="MDN JavaScript Guide" />
          </div>
          <div>
            <Label htmlFor="ar-url">URL</Label>
            <Input id="ar-url" required type="url" value={resUrl} onChange={(e) => setResUrl(e.target.value)} placeholder="https://developer.mozilla.org/..." />
          </div>
          <div>
            <Label htmlFor="ar-src">Publisher</Label>
            <Input id="ar-src" required value={resSource} onChange={(e) => setResSource(e.target.value)} />
          </div>
          <div className="flex gap-2">
            <SelectField value={resType} onChange={(e) => setResType(e.target.value)}>
              <option value="documentation">Documentation</option>
              <option value="course">Course</option>
              <option value="article">Article</option>
              <option value="video">Video</option>
              <option value="pdf">PDF</option>
            </SelectField>
            <Button type="submit"><Plus className="h-4 w-4" /></Button>
          </div>
        </form>
      </Card>

      {user?.role === "admin" && (
        <Card className="overflow-x-auto">
          <CardTitle className="text-base mb-3">User Accounts</CardTitle>
          <table className="w-full text-left text-xs min-w-[540px]">
            <thead className="border-b border-[#E9E7DD] text-[#747B8B] uppercase">
              <tr>
                <th className="py-2 pr-4">Name</th>
                <th className="py-2 pr-4">Email</th>
                <th className="py-2 pr-4">Role</th>
                <th className="py-2 pr-4">Status</th>
                <th className="py-2">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#E9E7DD]">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2.5 pr-4 font-semibold text-[#15213D]">{u.name}</td>
                  <td className="py-2.5 pr-4 text-[#747B8B]">{u.email}</td>
                  <td className="py-2.5 pr-4"><Badge variant="cream">{u.role}</Badge></td>
                  <td className="py-2.5 pr-4"><Badge variant={u.is_active ? "success" : "danger"}>{u.is_active ? "Active" : "Disabled"}</Badge></td>
                  <td className="py-2.5">
                    {u.id !== user.id && (
                      <Button size="sm" variant="secondary" onClick={() => toggleUser(u.id)}>
                        {u.is_active ? "Disable" : "Enable"}
                      </Button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}

      <Card className="space-y-3">
        <CardTitle className="text-base">Recent Resource Ingestion Logs</CardTitle>
        <CardDescription className="text-xs">Tracks robots.txt blocks, SSRF protections, and fetch errors.</CardDescription>
        {logs.length === 0 ? (
          <p className="text-xs text-[#747B8B]">No ingestion events recorded yet.</p>
        ) : (
          <div className="space-y-2 text-xs">
            {logs.slice(0, 15).map((l) => (
              <div key={l.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#E9E7DD] bg-[#FFF8E7] px-3 py-2">
                <div className="min-w-0">
                  <Badge variant={l.status === "ok" ? "success" : "warning"}>{l.status}</Badge>{" "}
                  <span className="font-semibold text-[#15213D] break-all">{l.source_url}</span>
                  {l.error_message && <p className="text-[#747B8B] mt-0.5">{l.error_message}</p>}
                </div>
                <span className="text-[#747B8B] shrink-0">{formatDateTime(l.created_at)}</span>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}

"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Download, Save, Trash2 } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardTitle } from "@/components/ui/card";
import { Input, Label, SelectField } from "@/components/ui/input";
import { Modal } from "@/components/ui/modal";
import { Skeleton } from "@/components/ui/progress";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/hooks/useToast";
import { api } from "@/lib/api";
import type { StudentProfile } from "@/types";

export default function SettingsPage() {
  const { logout, refreshUser } = useAuth();
  const router = useRouter();
  const toast = useToast();
  const [profile, setProfile] = useState<StudentProfile | null>(null);
  const [goalsText, setGoalsText] = useState("");
  const [saving, setSaving] = useState(false);
  const [deleteModal, setDeleteModal] = useState(false);

  useEffect(() => {
    api.get<StudentProfile>("/api/profile").then((p) => {
      setProfile(p);
      setGoalsText((p.learning_goals || []).join(", "));
    });
  }, []);

  const handleSave = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!profile) return;
    setSaving(true);
    try {
      const updated = await api.patch<StudentProfile>("/api/profile", {
        name: profile.name,
        education_level: profile.education_level || undefined,
        course: profile.course || undefined,
        semester: profile.semester || undefined,
        institution: profile.institution || undefined,
        preferred_language: profile.preferred_language,
        learning_goals: goalsText.split(",").map((s) => s.trim()).filter(Boolean),
        daily_study_minutes: Number(profile.daily_study_minutes) || 60,
        weekly_availability_hours: Number(profile.weekly_availability_hours) || 7,
        difficulty_preference: profile.difficulty_preference,
      });
      setProfile(updated);
      await refreshUser();
      toast.success("Preferences updated!");
    } catch (err) {
      toast.error("Could not save settings", err instanceof Error ? err.message : undefined);
    } finally {
      setSaving(false);
    }
  };

  const handleExport = async () => {
    try {
      const data = await api.get("/api/auth/export");
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "learnpath-ai-export.json";
      a.click();
      URL.revokeObjectURL(url);
      toast.success("Data exported");
    } catch {
      toast.error("Could not export account data");
    }
  };

  const handleDeleteAccount = async () => {
    try {
      await api.del("/api/auth/account");
      await logout();
      toast.info("Account deleted");
      router.push("/");
    } catch {
      toast.error("Could not delete account");
    }
  };

  if (!profile) return <Skeleton className="h-80 w-full" />;

  return (
    <div className="space-y-6 max-w-3xl">
      <div>
        <Badge variant="electric">Account &amp; Privacy</Badge>
        <h1 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold text-[#15213D] mt-2">
          Settings &amp; Preferences
        </h1>
      </div>

      <form onSubmit={handleSave} className="lp-card p-6 space-y-4">
        <CardTitle className="text-base">Learning Profile</CardTitle>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <Label htmlFor="set-name">Full Name</Label>
            <Input id="set-name" value={profile.name} onChange={(e) => setProfile({ ...profile, name: e.target.value })} />
          </div>
          <div>
            <Label htmlFor="set-lang">Preferred Language</Label>
            <SelectField id="set-lang" value={profile.preferred_language} onChange={(e) => setProfile({ ...profile, preferred_language: e.target.value })}>
              <option value="English">English</option>
              <option value="Hindi">Hindi</option>
              <option value="Spanish">Spanish</option>
              <option value="French">French</option>
              <option value="German">German</option>
            </SelectField>
          </div>
          <div>
            <Label htmlFor="set-edu">Education Level</Label>
            <Input id="set-edu" value={profile.education_level || ""} onChange={(e) => setProfile({ ...profile, education_level: e.target.value })} />
          </div>
          <div>
            <Label htmlFor="set-course">Course / Degree</Label>
            <Input id="set-course" value={profile.course || ""} onChange={(e) => setProfile({ ...profile, course: e.target.value })} />
          </div>
          <div>
            <Label htmlFor="set-daily">Daily Study Minutes</Label>
            <Input id="set-daily" type="number" min={10} max={600} value={profile.daily_study_minutes} onChange={(e) => setProfile({ ...profile, daily_study_minutes: Number(e.target.value) })} />
          </div>
          <div>
            <Label htmlFor="set-weekly">Weekly Hours</Label>
            <Input id="set-weekly" type="number" min={0.5} max={80} step={0.5} value={profile.weekly_availability_hours} onChange={(e) => setProfile({ ...profile, weekly_availability_hours: Number(e.target.value) })} />
          </div>
          <div>
            <Label htmlFor="set-diff">Difficulty Preference</Label>
            <SelectField
              id="set-diff"
              value={profile.difficulty_preference}
              onChange={(e) =>
                setProfile({
                  ...profile,
                  difficulty_preference: e.target.value as StudentProfile["difficulty_preference"],
                })
              }
            >
              <option value="adaptive">Adaptive</option>
              <option value="beginner">Beginner</option>
              <option value="intermediate">Intermediate</option>
              <option value="advanced">Advanced</option>
            </SelectField>
          </div>
          <div>
            <Label htmlFor="set-goals">Learning Goals (comma-separated)</Label>
            <Input id="set-goals" value={goalsText} onChange={(e) => setGoalsText(e.target.value)} />
          </div>
        </div>
        <Button type="submit" disabled={saving}>
          <Save className="h-4 w-4" />{saving ? "Saving…" : "Save Preferences"}
        </Button>
      </form>

      <Card className="space-y-4">
        <CardTitle className="text-base">Data Portability &amp; Deletion</CardTitle>
        <CardDescription>
          Export your learning records as JSON or permanently delete your account, uploads, and chat histories.
        </CardDescription>
        <div className="flex flex-wrap gap-3">
          <Button variant="secondary" onClick={handleExport}>
            <Download className="h-4 w-4" />Export My Data (JSON)
          </Button>
          <Button variant="danger" onClick={() => setDeleteModal(true)}>
            <Trash2 className="h-4 w-4" />Delete Account
          </Button>
        </div>
      </Card>

      <Modal open={deleteModal} onClose={() => setDeleteModal(false)} title="Delete your account?" description="This permanently removes your profile, uploaded files, quizzes, mastery history, and AI tutor chats.">
        <div className="flex justify-end gap-2">
          <Button variant="secondary" onClick={() => setDeleteModal(false)}>Cancel</Button>
          <Button variant="danger" onClick={handleDeleteAccount}>Yes, Permanently Delete</Button>
        </div>
      </Modal>
    </div>
  );
}

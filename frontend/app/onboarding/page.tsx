"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { ArrowLeft, ArrowRight, Check, Sparkles } from "lucide-react";
import { Logo } from "@/components/layout/Logo";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { Input, Label, SelectField } from "@/components/ui/input";
import { ProgressBar } from "@/components/ui/progress";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/hooks/useToast";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { SubjectItem } from "@/types";

const FORMAT_OPTIONS = ["documentation", "article", "video", "course", "pdf", "quiz"];
const EDUCATION_LEVELS = [
  "School (Grades 6–10)",
  "High School (Grades 11–12)",
  "Undergraduate / College",
  "Postgraduate / University",
  "Self-Learner / Professional",
];

export default function OnboardingPage() {
  const { user, loading, setOnboardingCompleted } = useAuth();
  const router = useRouter();
  const toast = useToast();
  const [step, setStep] = useState(0);
  const [subjects, setSubjects] = useState<SubjectItem[]>([]);
  const [submitting, setSubmitting] = useState(false);

  const [form, setForm] = useState({
    name: "",
    education_level: "",
    course: "",
    institution: "",
    semester: "",
    subjects_of_interest: [] as string[],
    learning_goals_text: "",
    preferred_language: "English",
    daily_study_minutes: 60,
    weekly_availability_hours: 7,
    target_completion_date: "",
    preferred_formats: ["documentation", "article", "video"] as string[],
    difficulty_preference: "adaptive" as "beginner" | "intermediate" | "advanced" | "adaptive",
  });

  useEffect(() => {
    if (!loading && !user) router.replace("/login");
    if (user) {
      setForm((prev) => ({ ...prev, name: prev.name || user.name }));
    }
  }, [loading, user, router]);

  useEffect(() => {
    api.get<SubjectItem[]>("/api/subjects").then(setSubjects).catch(() => {});
  }, []);

  const toggleItem = (key: "subjects_of_interest" | "preferred_formats", val: string) => {
    setForm((prev) => {
      const list = prev[key];
      return { ...prev, [key]: list.includes(val) ? list.filter((x) => x !== val) : [...list, val] };
    });
  };

  const handleComplete = async (skipToDashboard = false) => {
    setSubmitting(true);
    try {
      const goals = form.learning_goals_text
        .split(/[\n,]+/)
        .map((s) => s.trim())
        .filter(Boolean);
      await api.post("/api/onboarding/complete", {
        name: form.name || undefined,
        education_level: form.education_level || undefined,
        course: form.course || undefined,
        institution: form.institution || undefined,
        semester: form.semester || undefined,
        subjects_of_interest: form.subjects_of_interest,
        learning_goals: goals,
        preferred_language: form.preferred_language,
        daily_study_minutes: Number(form.daily_study_minutes) || 60,
        weekly_availability_hours: Number(form.weekly_availability_hours) || 7,
        target_completion_date: form.target_completion_date || undefined,
        preferred_formats: form.preferred_formats,
        difficulty_preference: form.difficulty_preference,
      });
      setOnboardingCompleted(true);
      toast.success("Learning profile ready!", skipToDashboard ? "Welcome to your dashboard." : "Try a quick diagnostic assessment next.");
      router.push(skipToDashboard ? "/dashboard" : "/assessment");
    } catch (err) {
      toast.error("Could not save preferences", err instanceof Error ? err.message : undefined);
    } finally {
      setSubmitting(false);
    }
  };

  const stepLabels = ["Academic Background", "Subjects & Goals", "Schedule & Formats"];

  return (
    <div className="min-h-screen graph-paper-bg py-10 px-4 sm:px-6">
      <div className="mx-auto max-w-2xl space-y-6">
        <div className="flex items-center justify-between">
          <Logo href="/" />
          <button
            type="button"
            onClick={() => handleComplete(true)}
            className="text-xs font-semibold text-[#747B8B] hover:text-[#0047FF] cursor-pointer"
          >
            Skip for now →
          </button>
        </div>

        <div className="electric-grid-bg rounded-[28px] border border-[#0039CC] p-6 sm:p-7 text-white space-y-3">
          <Badge variant="onElectric">
            <Sparkles className="h-3.5 w-3.5" />
            Step {step + 1} of 3 · {stepLabels[step]}
          </Badge>
          <h1 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold">
            Personalize your learning profile
          </h1>
          <p className="text-sm text-white/85">
            Every curriculum is unique—skip any optional question and update preferences anytime in Settings.
          </p>
          <div className="pt-1">
            <ProgressBar value={((step + 1) / 3) * 100} tone="success" className="bg-white/25" />
          </div>
        </div>

        <div className="lp-card p-6 sm:p-8 space-y-5">
          {step === 0 && (
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="sm:col-span-2">
                <Label htmlFor="ob-name">Your Name</Label>
                <Input id="ob-name" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
              </div>
              <div>
                <Label htmlFor="ob-edu">Education Level (optional)</Label>
                <SelectField
                  id="ob-edu"
                  value={form.education_level}
                  onChange={(e) => setForm({ ...form, education_level: e.target.value })}
                >
                  <option value="">Select level…</option>
                  {EDUCATION_LEVELS.map((lv) => (
                    <option key={lv} value={lv}>{lv}</option>
                  ))}
                </SelectField>
              </div>
              <div>
                <Label htmlFor="ob-sem">Semester / Grade (optional)</Label>
                <Input
                  id="ob-sem"
                  placeholder="e.g. Semester 4 or Grade 11"
                  value={form.semester}
                  onChange={(e) => setForm({ ...form, semester: e.target.value })}
                />
              </div>
              <div>
                <Label htmlFor="ob-course">Course / Degree / Track (optional)</Label>
                <Input
                  id="ob-course"
                  placeholder="e.g. B.Tech CS, Self-taught ML"
                  value={form.course}
                  onChange={(e) => setForm({ ...form, course: e.target.value })}
                />
              </div>
              <div>
                <Label htmlFor="ob-inst">Institution (optional)</Label>
                <Input
                  id="ob-inst"
                  placeholder="Optional"
                  value={form.institution}
                  onChange={(e) => setForm({ ...form, institution: e.target.value })}
                />
              </div>
            </div>
          )}

          {step === 1 && (
            <div className="space-y-5">
              <div>
                <Label>Subjects of Interest</Label>
                <div className="flex flex-wrap gap-2 mt-2">
                  {subjects.map((s) => {
                    const selected = form.subjects_of_interest.includes(s.name);
                    return (
                      <button
                        key={s.id}
                        type="button"
                        onClick={() => toggleItem("subjects_of_interest", s.name)}
                        className={cn(
                          "inline-flex items-center gap-1.5 rounded-full border px-4 py-2 text-xs font-semibold transition-all cursor-pointer",
                          selected
                            ? "border-[#0047FF] bg-[#0047FF] text-white"
                            : "border-[#E9E7DD] bg-white text-[#15213D] hover:border-[#0047FF]/45"
                        )}
                      >
                        {selected && <Check className="h-3.5 w-3.5" />}
                        {s.name}
                      </button>
                    );
                  })}
                </div>
              </div>

              <div>
                <Label htmlFor="ob-goals">Target Learning Goals (comma or new line separated)</Label>
                <textarea
                  id="ob-goals"
                  rows={3}
                  placeholder="e.g. Master Python OOP, Prepare for SQL interviews, Understand overfitting and evaluation metrics"
                  value={form.learning_goals_text}
                  onChange={(e) => setForm({ ...form, learning_goals_text: e.target.value })}
                  className="w-full rounded-2xl border border-[#E9E7DD] bg-white p-4 text-sm text-[#15213D] focus:border-[#0047FF] focus:outline-none focus:ring-2 focus:ring-[#0047FF]/15"
                />
              </div>

              <div>
                <Label htmlFor="ob-lang">Preferred Language</Label>
                <SelectField
                  id="ob-lang"
                  value={form.preferred_language}
                  onChange={(e) => setForm({ ...form, preferred_language: e.target.value })}
                >
                  <option value="English">English</option>
                  <option value="Hindi">Hindi</option>
                  <option value="Spanish">Spanish</option>
                  <option value="French">French</option>
                  <option value="German">German</option>
                </SelectField>
              </div>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-5">
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                <div>
                  <Label htmlFor="ob-daily">Daily Study Goal (minutes)</Label>
                  <Input
                    id="ob-daily"
                    type="number"
                    min={15}
                    max={480}
                    value={form.daily_study_minutes}
                    onChange={(e) => setForm({ ...form, daily_study_minutes: Number(e.target.value) })}
                  />
                </div>
                <div>
                  <Label htmlFor="ob-weekly">Weekly Study Availability (hours)</Label>
                  <Input
                    id="ob-weekly"
                    type="number"
                    min={1}
                    max={60}
                    step={0.5}
                    value={form.weekly_availability_hours}
                    onChange={(e) => setForm({ ...form, weekly_availability_hours: Number(e.target.value) })}
                  />
                </div>
                <div>
                  <Label htmlFor="ob-date">Target Completion Date (optional)</Label>
                  <Input
                    id="ob-date"
                    type="date"
                    value={form.target_completion_date}
                    onChange={(e) => setForm({ ...form, target_completion_date: e.target.value })}
                  />
                </div>
                <div>
                  <Label htmlFor="ob-diff">Starting Difficulty Preference</Label>
                  <SelectField
                    id="ob-diff"
                    value={form.difficulty_preference}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        difficulty_preference: e.target.value as typeof form.difficulty_preference,
                      })
                    }
                  >
                    <option value="adaptive">Adaptive (Recommended)</option>
                    <option value="beginner">Beginner</option>
                    <option value="intermediate">Intermediate</option>
                    <option value="advanced">Advanced</option>
                  </SelectField>
                </div>
              </div>

              <div>
                <Label>Preferred Resource Formats</Label>
                <div className="flex flex-wrap gap-2 mt-2">
                  {FORMAT_OPTIONS.map((fmt) => {
                    const selected = form.preferred_formats.includes(fmt);
                    return (
                      <button
                        key={fmt}
                        type="button"
                        onClick={() => toggleItem("preferred_formats", fmt)}
                        className={cn(
                          "rounded-full border px-4 py-2 text-xs font-semibold capitalize transition-all cursor-pointer",
                          selected
                            ? "border-[#0047FF] bg-[#EEF3FF] text-[#0047FF]"
                            : "border-[#E9E7DD] bg-white text-[#747B8B] hover:border-[#0047FF]/35"
                        )}
                      >
                        {fmt}
                      </button>
                    );
                  })}
                </div>
              </div>
            </div>
          )}

          <div className="flex items-center justify-between pt-4 border-t border-[#E9E7DD]">
            <Button
              type="button"
              variant="secondary"
              disabled={step === 0}
              onClick={() => setStep((s) => Math.max(0, s - 1))}
            >
              <ArrowLeft className="h-4 w-4" />
              Back
            </Button>

            {step < 2 ? (
              <Button type="button" onClick={() => setStep((s) => s + 1)}>
                Continue
                <ArrowRight className="h-4 w-4" />
              </Button>
            ) : (
              <Button type="button" onClick={() => handleComplete(false)} disabled={submitting}>
                {submitting ? "Saving…" : "Finish & Start Diagnostic"}
                <ArrowRight className="h-4 w-4" />
              </Button>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

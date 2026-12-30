"use client";

import React, { useEffect, useState } from "react";
import { BarChart3, Lightbulb } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Badge } from "@/components/ui/badge";
import { Card, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { SelectField } from "@/components/ui/input";
import { ProgressBar, Skeleton } from "@/components/ui/progress";
import { api } from "@/lib/api";
import { formatShortDate, prettyLabel, statusColor } from "@/lib/utils";
import type { CourseItem, PerformanceOverview, SubjectItem } from "@/types";

const DONUT_COLORS: Record<string, string> = {
  Strong: "#16845B",
  Good: "#0047FF",
  "Needs Practice": "#D99A29",
  Weak: "#D94848",
  "Not Assessed": "#CFCBC0",
};

export default function AnalyticsPage() {
  const [data, setData] = useState<PerformanceOverview | null>(null);
  const [subjects, setSubjects] = useState<SubjectItem[]>([]);
  const [courses, setCourses] = useState<CourseItem[]>([]);
  const [subjectId, setSubjectId] = useState("");
  const [courseId, setCourseId] = useState("");
  const [days, setDays] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      api.get<SubjectItem[]>("/api/subjects"),
      api.get<CourseItem[]>("/api/courses"),
    ]).then(([s, c]) => {
      setSubjects(s);
      setCourses(c);
    });
  }, []);

  useEffect(() => {
    setLoading(true);
    const qs = new URLSearchParams();
    if (subjectId) qs.set("subject_id", subjectId);
    if (courseId) qs.set("course_id", courseId);
    if (days) qs.set("days", days);
    api
      .get<PerformanceOverview>(`/api/performance/overview?${qs.toString()}`)
      .then(setData)
      .finally(() => setLoading(false));
  }, [subjectId, courseId, days]);

  const trendData = (data?.history || []).map((h, i) => ({
    label: `#${i + 1}`,
    score: h.score_percent,
    title: h.title,
  }));

  const pieData = (data?.completion_distribution || []).filter((x) => x.value > 0);

  return (
    <div className="space-y-6">
      <div className="electric-grid-bg rounded-[28px] border border-[#0039CC] p-6 sm:p-8 text-white space-y-2">
        <Badge variant="onElectric"><BarChart3 className="h-3.5 w-3.5" />Learning Analytics</Badge>
        <h1 className="font-[var(--font-display)] text-2xl sm:text-3xl font-extrabold">
          Evidence-backed performance insights
        </h1>
        <p className="text-sm text-white/85 max-w-2xl">
          Every chart and insight is computed strictly from your recorded quizzes, diagnostics, and revision outcomes.
        </p>
      </div>

      {/* Filters */}
      <div className="lp-card p-4 flex flex-wrap gap-3">
        <SelectField value={days} onChange={(e) => setDays(e.target.value)} className="w-40 h-9.5 text-xs">
          <option value="">All Time</option>
          <option value="7">Last 7 days</option>
          <option value="30">Last 30 days</option>
          <option value="90">Last 90 days</option>
        </SelectField>
        <SelectField value={subjectId} onChange={(e) => { setSubjectId(e.target.value); setCourseId(""); }} className="w-48 h-9.5 text-xs">
          <option value="">All Subjects</option>
          {subjects.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
        </SelectField>
        <SelectField value={courseId} onChange={(e) => setCourseId(e.target.value)} className="w-56 h-9.5 text-xs">
          <option value="">All Courses</option>
          {courses
            .filter((c) => !subjectId || String(c.subject_id) === subjectId)
            .map((c) => <option key={c.id} value={c.id}>{c.title}</option>)}
        </SelectField>
      </div>

      {loading || !data ? (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          <Skeleton className="h-72" />
          <Skeleton className="h-72" />
        </div>
      ) : (
        <>
          {/* Insights */}
          <Card className="bg-[#FFF8E7] border-[#0047FF]/20 space-y-2.5">
            <div className="flex items-center gap-2">
              <Lightbulb className="h-4.5 w-4.5 text-[#0047FF]" />
              <CardTitle className="text-base">Actionable Insights</CardTitle>
            </div>
            <ul className="space-y-1.5 text-sm text-[#15213D]">
              {data.insights.map((ins, idx) => (
                <li key={idx}>• {ins}</li>
              ))}
            </ul>
            <p className="text-[11px] text-[#747B8B] pt-1">{data.disclaimer}</p>
          </Card>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            {/* Trend Line Chart */}
            <Card>
              <CardHeader>
                <div>
                  <CardTitle className="text-base">Assessment Score Trend</CardTitle>
                  <CardDescription className="text-xs">Sequential submitted assessments (%)</CardDescription>
                </div>
              </CardHeader>
              <div className="h-64">
                {trendData.length > 0 ? (
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={trendData}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E9E7DD" />
                      <XAxis dataKey="label" tick={{ fontSize: 11, fill: "#747B8B" }} />
                      <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#747B8B" }} />
                      <Tooltip />
                      <Line type="monotone" dataKey="score" stroke="#0047FF" strokeWidth={3} dot={{ r: 4 }} />
                    </LineChart>
                  </ResponsiveContainer>
                ) : (
                  <div className="flex h-full items-center justify-center text-sm text-[#747B8B]">
                    Submit assessments to view your trend line.
                  </div>
                )}
              </div>
            </Card>

            {/* Subject Bar Chart */}
            <Card>
              <CardHeader>
                <div>
                  <CardTitle className="text-base">Subject-Wise Average Mastery</CardTitle>
                  <CardDescription className="text-xs">Average across assessed topics</CardDescription>
                </div>
              </CardHeader>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.subject_breakdown.slice(0, 6)}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E9E7DD" vertical={false} />
                    <XAxis dataKey="subject_name" tick={{ fontSize: 10, fill: "#747B8B" }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: "#747B8B" }} />
                    <Tooltip />
                    <Bar dataKey="average_mastery" fill="#0047FF" radius={[8, 8, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </Card>

            {/* Donut Completion Status */}
            <Card>
              <CardHeader>
                <div>
                  <CardTitle className="text-base">Topic Status Distribution</CardTitle>
                  <CardDescription className="text-xs">Strong, Good, Needs Practice, Weak, Not Assessed</CardDescription>
                </div>
              </CardHeader>
              <div className="h-64 flex flex-col sm:flex-row items-center gap-4">
                <div className="h-52 w-full sm:w-52">
                  <ResponsiveContainer width="100%" height="100%">
                    <PieChart>
                      <Pie data={pieData} dataKey="value" nameKey="name" innerRadius={48} outerRadius={78} paddingAngle={2}>
                        {pieData.map((entry) => (
                          <Cell key={entry.name} fill={DONUT_COLORS[entry.name] || "#CFCBC0"} />
                        ))}
                      </Pie>
                      <Tooltip />
                    </PieChart>
                  </ResponsiveContainer>
                </div>
                <div className="space-y-1.5 text-xs">
                  {data.completion_distribution.map((d) => (
                    <div key={d.name} className="flex items-center gap-2">
                      <span className="h-3 w-3 rounded-full shrink-0" style={{ backgroundColor: DONUT_COLORS[d.name] || "#CFCBC0" }} />
                      <span className="text-[#15213D] font-medium">{d.name}:</span>
                      <span className="text-[#747B8B]">{d.value}</span>
                    </div>
                  ))}
                </div>
              </div>
            </Card>

            {/* Topic Mastery Progress Bars */}
            <Card className="space-y-3 max-h-[340px] overflow-y-auto">
              <CardTitle className="text-base">Topic-Level Mastery</CardTitle>
              {data.topic_mastery.map((t) => (
                <div key={t.topic_id} className="space-y-1">
                  <div className="flex flex-wrap items-center justify-between gap-2 text-xs">
                    <span className="font-semibold text-[#15213D]">{t.topic_title}</span>
                    <div className="flex items-center gap-1.5">
                      <Badge variant={statusColor(t.confidence_level)}>{prettyLabel(t.confidence_level)}</Badge>
                      <span className="font-bold text-[#15213D]">{t.mastery_score != null ? `${t.mastery_score}%` : "—"}</span>
                    </div>
                  </div>
                  <ProgressBar
                    value={t.mastery_score || 0}
                    tone={t.status_label === "strong" ? "success" : t.status_label === "weak" ? "danger" : t.status_label === "needs_practice" ? "warning" : "electric"}
                  />
                </div>
              ))}
            </Card>
          </div>

          {/* Recent Quiz Results Table */}
          <Card className="overflow-x-auto">
            <CardTitle className="text-base mb-4">Assessment History</CardTitle>
            {data.history.length === 0 ? (
              <p className="text-sm text-[#747B8B]">No submitted assessments yet.</p>
            ) : (
              <table className="w-full text-left text-xs min-w-[540px]">
                <thead className="border-b border-[#E9E7DD] text-[#747B8B] uppercase tracking-wider">
                  <tr>
                    <th className="py-2.5 pr-4">Title</th>
                    <th className="py-2.5 pr-4">Type</th>
                    <th className="py-2.5 pr-4">Difficulty</th>
                    <th className="py-2.5 pr-4">Score</th>
                    <th className="py-2.5">Submitted</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E9E7DD]">
                  {data.history.map((h) => (
                    <tr key={h.assessment_id}>
                      <td className="py-3 pr-4 font-semibold text-[#15213D]">{h.title}</td>
                      <td className="py-3 pr-4"><Badge variant="cream">{prettyLabel(h.assessment_type)}</Badge></td>
                      <td className="py-3 pr-4 capitalize">{h.difficulty}</td>
                      <td className="py-3 pr-4 font-bold text-[#0047FF]">{h.score_percent}% ({h.correct_count}/{h.total_questions})</td>
                      <td className="py-3 text-[#747B8B]">{formatShortDate(h.submitted_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </Card>
        </>
      )}
    </div>
  );
}

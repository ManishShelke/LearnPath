"use client";

import Link from "next/link";
import { motion } from "framer-motion";
import {
  ArrowRight,
  BarChart3,
  Bot,
  BookOpen,
  CheckCircle2,
  Compass,
  Globe,
  HelpCircle,
  Map,
  RotateCcw,
  ShieldCheck,
  Sparkles,
  Target,
} from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { ProgressBar } from "@/components/ui/progress";

const FEATURES = [
  {
    icon: Compass,
    title: "Diagnostic Knowledge Mapping",
    desc: "Quick subject-level assessments distinguish preliminary estimates from confirmed mastery—never judging you by page-view time.",
  },
  {
    icon: Target,
    title: "Explainable Gap Detection",
    desc: "Pinpoint strong, developing, and weak concepts across every subject using weighted accuracy, difficulty, and repeated-mistake signals.",
  },
  {
    icon: Globe,
    title: "Verified Resource Discovery",
    desc: "Queries open academic APIs (OpenAlex, arXiv, Wikipedia, Open Library) and curated official docs while respecting robots.txt and source attribution.",
  },
  {
    icon: Bot,
    title: "Cited AI Tutor & RAG",
    desc: "Switch between Simple, Step-by-Step, Socratic, Practice, Revision, and Code modes with page-level citations from your uploaded PDFs, DOCX, and PPTX files.",
  },
  {
    icon: HelpCircle,
    title: "Adaptive Quiz Engine",
    desc: "MCQ, True/False, Fill-in-the-Blank, Short Answer, Coding, and Scenario questions that scale difficulty from your rolling topic mastery.",
  },
  {
    icon: RotateCcw,
    title: "Smart Spaced Revision",
    desc: "Configurable SM-2 review scheduling turns missed concepts into bite-sized flashcards and timely recall reminders.",
  },
];

const STEPS = [
  {
    step: "01",
    title: "Set Your Learning Goals",
    desc: "Tell us your education level, subjects of interest, preferred formats, and realistic weekly study hours—skip anything optional.",
  },
  {
    step: "02",
    title: "Take a Quick Diagnostic",
    desc: "Answer a short assessment in the subjects you choose to reveal baseline strengths, gaps, and prerequisite priorities.",
  },
  {
    step: "03",
    title: "Follow Your Adaptive Path",
    desc: "Learn with cited resources, ask the AI tutor, practice adaptive quizzes, and watch real progress analytics update after every assessment.",
  },
];

export default function LandingPage() {
  return (
    <div className="min-h-screen flex flex-col">
      <Navbar />

      <main className="flex-1">
        {/* Hero Section */}
        <section
          id="home"
          className="mx-auto max-w-7xl px-4 pt-12 pb-16 sm:px-6 lg:px-8 lg:pt-18 lg:pb-22"
        >
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 lg:gap-12 items-center">
            <motion.div
              initial={{ opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.45 }}
              className="lg:col-span-7 space-y-6"
            >
              <Badge variant="electric" className="px-4 py-1.5 text-xs font-semibold">
                <Sparkles className="h-3.5 w-3.5" />
                Adaptive · Cited RAG · Explainable AI
              </Badge>

              <h1 className="font-[var(--font-display)] text-4xl sm:text-5xl lg:text-[56px] font-extrabold tracking-tight text-[#15213D] leading-[1.07]">
                Every Student Learns Differently.{" "}
                <span className="text-[#0047FF]">Your AI Should Too.</span>
              </h1>

              <p className="max-w-xl text-base sm:text-lg text-[#747B8B] leading-relaxed">
                Learn smarter with an AI-powered learning assistant that understands your
                progress, finds your knowledge gaps, and builds a personalized path to
                success.
              </p>

              <div className="flex flex-wrap items-center gap-3.5 pt-1">
                <Link href="/register">
                  <Button size="lg">
                    Start Learning
                    <ArrowRight className="h-4.5 w-4.5" />
                  </Button>
                </Link>
                <a href="#features">
                  <Button variant="secondary" size="lg">
                    Explore Features
                  </Button>
                </a>
              </div>

              <div className="flex flex-wrap gap-x-6 gap-y-2 pt-2 text-xs font-medium text-[#747B8B]">
                <span className="inline-flex items-center gap-1.5">
                  <CheckCircle2 className="h-4 w-4 text-[#16845B]" />
                  School, college &amp; self-learners
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <ShieldCheck className="h-4 w-4 text-[#0047FF]" />
                  Private uploads &amp; real source links
                </span>
                <span className="inline-flex items-center gap-1.5">
                  <BookOpen className="h-4 w-4 text-[#D99A29]" />
                  Works locally even without an LLM key
                </span>
              </div>
            </motion.div>

            {/* Illustrative Dashboard Preview */}
            <motion.div
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.1 }}
              className="lg:col-span-5"
            >
              <div className="electric-grid-bg rounded-[28px] border border-[#0039CC] p-5 sm:p-6 text-white shadow-[0_22px_48px_-22px_rgba(0,71,255,0.52)]">
                <div className="flex items-center justify-between gap-2 mb-4">
                  <Badge variant="onElectric">Illustrative Preview</Badge>
                  <span className="text-[11px] text-white/80 font-medium">
                    Sample Python Roadmap
                  </span>
                </div>

                <div className="rounded-2xl bg-white p-4 text-[#15213D] space-y-4">
                  <div className="flex items-center justify-between">
                    <div>
                      <p className="text-[11px] font-semibold uppercase tracking-wide text-[#747B8B]">
                        Topic Mastery Snapshot
                      </p>
                      <p className="font-[var(--font-display)] text-lg font-extrabold">
                        Python Foundations
                      </p>
                    </div>
                    <span className="rounded-full bg-[#EEF3FF] px-3 py-1 text-xs font-bold text-[#0047FF]">
                      Example
                    </span>
                  </div>

                  <div className="space-y-3">
                    {[
                      { label: "Variables & Types", state: "Strong", val: 88, tone: "success" as const },
                      { label: "Control Flow & Loops", state: "Good", val: 72, tone: "electric" as const },
                      { label: "Functions & Scope", state: "Needs Practice", val: 52, tone: "warning" as const },
                      { label: "OOP & Classes", state: "Weak", val: 34, tone: "danger" as const },
                    ].map((row) => (
                      <div key={row.label} className="space-y-1">
                        <div className="flex items-center justify-between text-xs font-semibold">
                          <span>{row.label}</span>
                          <span className="text-[#747B8B]">{row.state}</span>
                        </div>
                        <ProgressBar value={row.val} tone={row.tone} />
                      </div>
                    ))}
                  </div>

                  <div className="rounded-xl bg-[#FFF8E7] border border-[#E9E7DD] p-3">
                    <p className="text-[11px] font-bold text-[#0047FF] mb-0.5">
                      Next Recommended Action
                    </p>
                    <p className="text-xs text-[#15213D] leading-relaxed">
                      Focus on <strong>Functions &amp; OOP</strong> before advancing to file-based projects.
                    </p>
                  </div>
                </div>
                <p className="mt-3 text-[11px] text-white/75">
                  Preview illustration only — your dashboard computes every score solely from your own assessments.
                </p>
              </div>
            </motion.div>
          </div>
        </section>

        {/* Features Section */}
        <section id="features" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="max-w-2xl mb-10 space-y-3">
            <Badge variant="cream">Core Platform Capabilities</Badge>
            <h2 className="font-[var(--font-display)] text-3xl sm:text-4xl font-extrabold tracking-tight text-[#15213D]">
              Built to understand <span className="text-[#0047FF]">how you actually learn</span>
            </h2>
            <p className="text-sm sm:text-base text-[#747B8B]">
              Every module works together—from your initial diagnostic through verified reading, cited tutoring, adaptive quizzes, and spaced repetition.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {FEATURES.map((f) => {
              const Icon = f.icon;
              return (
                <div key={f.title} className="lp-card-interactive p-6 space-y-3">
                  <div className="flex h-11 w-11 items-center justify-center rounded-2xl bg-[#EEF3FF] text-[#0047FF]">
                    <Icon className="h-5.5 w-5.5" />
                  </div>
                  <h3 className="font-[var(--font-display)] text-lg font-bold text-[#15213D]">
                    {f.title}
                  </h3>
                  <p className="text-sm text-[#747B8B] leading-relaxed">{f.desc}</p>
                </div>
              );
            })}
          </div>
        </section>

        {/* How It Works */}
        <section id="how-it-works" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="lp-card p-7 sm:p-10">
            <div className="max-w-2xl mb-10 space-y-2.5">
              <Badge variant="electric">How It Works</Badge>
              <h2 className="font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
                From blank slate to structured mastery in three steps
              </h2>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
              {STEPS.map((s) => (
                <div
                  key={s.step}
                  className="rounded-3xl border border-[#E9E7DD] bg-[#FFF8E7] p-6 space-y-3"
                >
                  <span className="inline-flex h-10 w-10 items-center justify-center rounded-2xl bg-[#0047FF] font-[var(--font-mono)] text-sm font-bold text-white">
                    {s.step}
                  </span>
                  <h3 className="font-[var(--font-display)] text-lg font-bold text-[#15213D]">
                    {s.title}
                  </h3>
                  <p className="text-sm text-[#747B8B] leading-relaxed">{s.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* AI Tutor & Analytics Showcase */}
        <section id="about" className="mx-auto max-w-7xl px-4 py-16 sm:px-6 lg:px-8">
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="lp-card p-7 sm:p-8 space-y-5">
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-[#EEF3FF] text-[#0047FF]">
                  <Bot className="h-5 w-5" />
                </span>
                <div>
                  <Badge variant="electric">AI Tutor Showcase</Badge>
                  <h3 className="font-[var(--font-display)] text-xl font-extrabold text-[#15213D] mt-1">
                    Six tutoring modes, grounded in your notes
                  </h3>
                </div>
              </div>
              <p className="text-sm text-[#747B8B] leading-relaxed">
                Upload lecture PDFs, DOCX guides, PPTX decks, or TXT notes. LearnPath AI chunks, embeds, and retrieves relevant passages with page references—explicitly distinguishing document-derived facts from general knowledge.
              </p>
              <div className="flex flex-wrap gap-2">
                {["Simple", "Step-by-Step", "Practice", "Socratic Hints", "Revision Notes", "Code Walkthrough"].map((m) => (
                  <Badge key={m} variant="cream">{m}</Badge>
                ))}
              </div>
              <div className="rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7] p-4 space-y-2 text-xs">
                <p className="font-semibold text-[#15213D]">Why this matters:</p>
                <p className="text-[#747B8B] leading-relaxed">
                  Retrieved documents are treated strictly as untrusted data with prompt-injection filtering, and citations never invent page numbers.
                </p>
              </div>
            </div>

            <div className="lp-card p-7 sm:p-8 space-y-5">
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-2xl bg-[#E8F5EF] text-[#16845B]">
                  <BarChart3 className="h-5 w-5" />
                </span>
                <div>
                  <Badge variant="success">Explainable Analytics</Badge>
                  <h3 className="font-[var(--font-display)] text-xl font-extrabold text-[#15213D] mt-1">
                    Transparent mastery, not vanity metrics
                  </h3>
                </div>
              </div>
              <p className="text-sm text-[#747B8B] leading-relaxed">
                Track progress trends, subject accuracy, repeated mistakes, and spaced-recall readiness—powered by configurable scoring heuristics rather than black-box labels or inflated time-on-page counters.
              </p>
              <div className="grid grid-cols-2 gap-3 text-xs">
                <div className="rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7] p-3.5">
                  <p className="font-bold text-[#15213D]">30% Knowledge Gap</p>
                  <p className="text-[#747B8B] mt-0.5">Weighted by topic accuracy &amp; repeats</p>
                </div>
                <div className="rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7] p-3.5">
                  <p className="font-bold text-[#15213D]">25% Prerequisites</p>
                  <p className="text-[#747B8B] mt-0.5">Prioritizes unlocking concepts</p>
                </div>
                <div className="rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7] p-3.5">
                  <p className="font-bold text-[#15213D]">20% Goal Alignment</p>
                  <p className="text-[#747B8B] mt-0.5">Semantic match to your objectives</p>
                </div>
                <div className="rounded-2xl border border-[#E9E7DD] bg-[#FFF8E7] p-3.5">
                  <p className="font-bold text-[#15213D]">25% Fit &amp; Format</p>
                  <p className="text-[#747B8B] mt-0.5">Difficulty, format &amp; language</p>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Bottom CTA Banner */}
        <section className="mx-auto max-w-7xl px-4 pb-20 sm:px-6 lg:px-8">
          <div className="electric-grid-bg rounded-[28px] border border-[#0039CC] px-6 py-12 sm:px-12 sm:py-16 text-center text-white shadow-[0_22px_48px_-20px_rgba(0,71,255,0.5)]">
            <Badge variant="onElectric" className="mb-4">
              <Map className="h-3.5 w-3.5" />
              Your Personalized Study Roadmap Awaits
            </Badge>
            <h2 className="font-[var(--font-display)] text-3xl sm:text-4xl font-extrabold tracking-tight max-w-2xl mx-auto">
              Turn study confusion into clear daily progress.
            </h2>
            <p className="mt-3 text-sm sm:text-base text-white/85 max-w-xl mx-auto">
              Create your free student account, choose your subjects, and let LearnPath AI build a roadmap tailored to your actual knowledge.
            </p>
            <div className="mt-7 flex flex-wrap items-center justify-center gap-3.5">
              <Link href="/register">
                <Button variant="cream" size="lg">
                  Start Learning Free
                  <ArrowRight className="h-4.5 w-4.5" />
                </Button>
              </Link>
              <Link href="/login">
                <Button variant="outlineWhite" size="lg">
                  Sign In
                </Button>
              </Link>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}

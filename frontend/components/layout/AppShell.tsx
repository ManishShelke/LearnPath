"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  BarChart3,
  Bell,
  BookOpen,
  Bot,
  Calendar,
  ChevronLeft,
  ChevronRight,
  Compass,
  FileText,
  Flame,
  Globe,
  HelpCircle,
  LayoutDashboard,
  LogOut,
  Map,
  Menu,
  RotateCcw,
  Search,
  Settings,
  Shield,
  X,
} from "lucide-react";
import { Logo } from "./Logo";
import { useAuth } from "@/hooks/useAuth";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";
import type { NotificationItem } from "@/types";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/assessment", label: "Diagnostic", icon: Compass },
  { href: "/learning-path", label: "My Learning Path", icon: Map },
  { href: "/quizzes", label: "Adaptive Quizzes", icon: HelpCircle },
  { href: "/tutor", label: "AI Tutor", icon: Bot },
  { href: "/resources", label: "Resources", icon: Globe },
  { href: "/revision", label: "Smart Revision", icon: RotateCcw },
  { href: "/schedule", label: "Study Planner", icon: Calendar },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/subjects", label: "Subjects & Syllabus", icon: BookOpen },
  { href: "/documents", label: "Documents & Notes", icon: FileText },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, loading, logout, studyStreakDays } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);
  const [searchQuery, setSearchQuery] = useState("");

  useEffect(() => {
    if (!loading && !user) {
      router.replace("/login");
    }
  }, [loading, user, router]);

  useEffect(() => {
    if (!user) return;
    api
      .get<NotificationItem[]>("/api/notifications")
      .then((list) => setUnreadCount(list.filter((n) => !n.is_read).length))
      .catch(() => {});
  }, [user, pathname]);

  if (loading || !user) {
    return (
      <div className="min-h-screen graph-paper-bg flex items-center justify-center p-6">
        <div className="lp-card px-8 py-6 text-center space-y-2">
          <div className="mx-auto h-8 w-8 animate-spin rounded-full border-3 border-[#0047FF]/25 border-t-[#0047FF]" />
          <p className="text-sm font-medium text-[#747B8B]">Loading your learning workspace…</p>
        </div>
      </div>
    );
  }

  const allNav =
    user.role === "admin" || user.role === "educator"
      ? [...NAV_ITEMS, { href: "/admin", label: "Admin Panel", icon: Shield }]
      : NAV_ITEMS;

  const handleGlobalSearch = (e: React.FormEvent) => {
    e.preventDefault();
    const q = searchQuery.trim();
    if (q) router.push(`/resources?q=${encodeURIComponent(q)}`);
  };

  const handleLogout = async () => {
    await logout();
    router.push("/");
  };

  const renderSidebarLinks = (compact: boolean, onClickItem?: () => void) => (
    <nav aria-label="Workspace navigation" className="flex-1 space-y-1 overflow-y-auto px-3 py-2">
      {allNav.map((item) => {
        const Icon = item.icon;
        const active = pathname === item.href || (item.href !== "/dashboard" && pathname.startsWith(item.href + "/"));
        return (
          <Link
            key={item.href}
            href={item.href}
            onClick={onClickItem}
            title={compact ? item.label : undefined}
            className={cn(
              "flex items-center gap-3 rounded-2xl px-3.5 py-2.5 text-sm font-semibold transition-all",
              active
                ? "bg-[#0047FF] text-white shadow-[0_8px_18px_-10px_rgba(0,71,255,0.65)]"
                : "text-[#15213D]/80 hover:bg-[#FFF8E7] hover:text-[#0047FF]"
            )}
          >
            <Icon className="h-4.5 w-4.5 shrink-0" />
            {!compact && <span className="truncate">{item.label}</span>}
          </Link>
        );
      })}
    </nav>
  );

  const initials = user.name
    .split(" ")
    .map((p) => p[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <div className="min-h-screen flex graph-paper-bg">
      {/* Desktop Sidebar */}
      <aside
        className={cn(
          "hidden lg:flex flex-col sticky top-0 h-screen border-r border-[#E9E7DD] bg-white transition-all duration-200 shrink-0",
          collapsed ? "w-[78px]" : "w-[258px]"
        )}
      >
        <div className="flex h-16 items-center justify-between px-4 border-b border-[#E9E7DD]">
          {!collapsed ? <Logo href="/dashboard" /> : <Link href="/dashboard" className="mx-auto text-[#0047FF] font-extrabold text-lg">LP</Link>}
          <button
            type="button"
            onClick={() => setCollapsed((v) => !v)}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="hidden lg:inline-flex rounded-xl border border-[#E9E7DD] bg-[#FFF8E7] p-1.5 text-[#747B8B] hover:text-[#0047FF]"
          >
            {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
          </button>
        </div>

        {renderSidebarLinks(collapsed)}

        <div className="border-t border-[#E9E7DD] p-3">
          {!collapsed && studyStreakDays > 0 && (
            <div className="mb-2 flex items-center gap-2 rounded-2xl bg-[#FDF5E4] border border-[#D99A29]/25 px-3 py-2 text-xs font-semibold text-[#9A6A10]">
              <Flame className="h-4 w-4 shrink-0" />
              <span>{studyStreakDays}-day study streak</span>
            </div>
          )}
          <button
            type="button"
            onClick={handleLogout}
            className={cn(
              "flex w-full items-center gap-3 rounded-2xl px-3.5 py-2.5 text-sm font-semibold text-[#747B8B] hover:bg-[#FDECEC] hover:text-[#D94848] transition-colors cursor-pointer",
              collapsed && "justify-center px-0"
            )}
          >
            <LogOut className="h-4.5 w-4.5 shrink-0" />
            {!collapsed && <span>Sign Out</span>}
          </button>
        </div>
      </aside>

      {/* Mobile Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-[#15213D]/45" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 flex w-[272px] max-w-[85vw] flex-col bg-white h-full border-r border-[#E9E7DD] shadow-2xl">
            <div className="flex h-16 items-center justify-between px-4 border-b border-[#E9E7DD]">
              <Logo href="/dashboard" />
              <button
                type="button"
                onClick={() => setMobileOpen(false)}
                aria-label="Close navigation drawer"
                className="rounded-xl border border-[#E9E7DD] p-1.5 text-[#15213D]"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            {renderSidebarLinks(false, () => setMobileOpen(false))}
            <div className="border-t border-[#E9E7DD] p-3">
              <button
                type="button"
                onClick={handleLogout}
                className="flex w-full items-center gap-3 rounded-2xl px-3.5 py-2.5 text-sm font-semibold text-[#D94848] hover:bg-[#FDECEC]"
              >
                <LogOut className="h-4.5 w-4.5" />
                <span>Sign Out</span>
              </button>
            </div>
          </aside>
        </div>
      )}

      {/* Main Content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-3 border-b border-[#E9E7DD] bg-[#FFF8E7]/95 backdrop-blur-sm px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3 min-w-0">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open menu"
              className="lg:hidden rounded-xl border border-[#E9E7DD] bg-white p-2 text-[#15213D]"
            >
              <Menu className="h-5 w-5" />
            </button>

            <form onSubmit={handleGlobalSearch} className="hidden sm:flex relative w-64 md:w-80">
              <Search className="pointer-events-none absolute left-3.5 top-1/2 -translate-y-1/2 h-4 w-4 text-[#747B8B]" />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search resources, topics…"
                aria-label="Search learning resources"
                className="h-9.5 w-full rounded-full border border-[#E9E7DD] bg-white pl-10 pr-4 text-xs sm:text-sm text-[#15213D] placeholder:text-[#747B8B]/75 focus:border-[#0047FF] focus:outline-none focus:ring-2 focus:ring-[#0047FF]/15"
              />
            </form>
          </div>

          <div className="flex items-center gap-2.5">
            <Link
              href="/notifications"
              aria-label={`Notifications (${unreadCount} unread)`}
              className="relative inline-flex h-9.5 w-9.5 items-center justify-center rounded-full border border-[#E9E7DD] bg-white text-[#15213D] hover:border-[#0047FF]/45 hover:text-[#0047FF] transition-colors"
            >
              <Bell className="h-4.5 w-4.5" />
              {unreadCount > 0 && (
                <span className="absolute -top-0.5 -right-0.5 flex h-4.5 min-w-4.5 items-center justify-center rounded-full bg-[#0047FF] px-1 text-[10px] font-bold text-white">
                  {unreadCount > 9 ? "9+" : unreadCount}
                </span>
              )}
            </Link>

            <Link
              href="/settings"
              aria-label="Settings"
              className="hidden sm:inline-flex h-9.5 w-9.5 items-center justify-center rounded-full border border-[#E9E7DD] bg-white text-[#15213D] hover:border-[#0047FF]/45 hover:text-[#0047FF] transition-colors"
            >
              <Settings className="h-4.5 w-4.5" />
            </Link>

            <Link
              href="/settings"
              className="flex items-center gap-2.5 rounded-full border border-[#E9E7DD] bg-white py-1 pl-1.5 pr-3 hover:border-[#0047FF]/45 transition-colors"
            >
              <span className="flex h-7 w-7 items-center justify-center rounded-full bg-[#0047FF] text-[11px] font-bold text-white">
                {initials}
              </span>
              <span className="hidden md:block text-xs font-semibold text-[#15213D] max-w-[120px] truncate">
                {user.name}
              </span>
            </Link>
          </div>
        </header>

        <main className="flex-1 px-4 py-6 sm:px-6 lg:px-8 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}

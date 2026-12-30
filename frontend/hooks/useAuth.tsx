"use client";

import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api, getStoredToken, setStoredToken } from "@/lib/api";
import type { User } from "@/types";

interface AuthContextValue {
  user: User | null;
  onboardingCompleted: boolean;
  studyStreakDays: number;
  loading: boolean;
  login: (email: string, password: string) => Promise<{ onboardingCompleted: boolean; role: string }>;
  register: (name: string, email: string, password: string, role?: string) => Promise<void>;
  logout: () => Promise<void>;
  refreshUser: () => Promise<void>;
  setOnboardingCompleted: (val: boolean) => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [onboardingCompleted, setOnboardingCompleted] = useState(false);
  const [studyStreakDays, setStudyStreakDays] = useState(0);
  const [loading, setLoading] = useState(true);

  const refreshUser = useCallback(async () => {
    try {
      const data = await api.get<{
        user: User;
        onboarding_completed: boolean;
        study_streak_days: number;
      }>("/api/auth/me");
      setUser(data.user);
      setOnboardingCompleted(data.onboarding_completed);
      setStudyStreakDays(data.study_streak_days || 0);
    } catch {
      setUser(null);
      setOnboardingCompleted(false);
      setStoredToken(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const token = getStoredToken();
    if (!token) {
      // Also probe cookie session silently once
      refreshUser();
      return;
    }
    refreshUser();
  }, [refreshUser]);

  const login = useCallback(async (email: string, password: string) => {
    const data = await api.post<{
      access_token: string;
      user: User;
      onboarding_completed: boolean;
    }>("/api/auth/login", { email, password });
    setStoredToken(data.access_token);
    setUser(data.user);
    setOnboardingCompleted(data.onboarding_completed);
    return { onboardingCompleted: data.onboarding_completed, role: data.user.role };
  }, []);

  const register = useCallback(
    async (name: string, email: string, password: string, role = "student") => {
      const data = await api.post<{
        access_token: string;
        user: User;
        onboarding_completed: boolean;
      }>("/api/auth/register", { name, email, password, role });
      setStoredToken(data.access_token);
      setUser(data.user);
      setOnboardingCompleted(data.onboarding_completed);
    },
    []
  );

  const logout = useCallback(async () => {
    try {
      await api.post("/api/auth/logout");
    } catch {
      // proceed clearing client state regardless
    }
    setStoredToken(null);
    setUser(null);
    setOnboardingCompleted(false);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        onboardingCompleted,
        studyStreakDays,
        loading,
        login,
        register,
        logout,
        refreshUser,
        setOnboardingCompleted,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}

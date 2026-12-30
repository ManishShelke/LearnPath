"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Logo } from "@/components/layout/Logo";
import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/input";
import { api } from "@/lib/api";

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const handleRequest = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const res = await api.post<{ message: string; dev_reset_token?: string }>(
        "/api/auth/forgot-password",
        { email }
      );
      setMessage(res.message);
      if (res.dev_reset_token) setResetToken(res.dev_reset_token);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to prepare reset token.");
    } finally {
      setBusy(false);
    }
  };

  const handleReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError("");
    setMessage("");
    try {
      const res = await api.post<{ message: string }>("/api/auth/reset-password", {
        token: resetToken,
        new_password: newPassword,
      });
      setMessage(res.message);
      setResetToken("");
      setNewPassword("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not reset password.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="min-h-screen graph-paper-bg flex flex-col justify-center items-center px-4 py-12">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center space-y-2">
          <div className="flex justify-center"><Logo href="/" /></div>
          <h1 className="font-[var(--font-display)] text-2xl font-extrabold text-[#15213D]">
            Reset your password
          </h1>
        </div>

        <div className="lp-card p-6 sm:p-8 space-y-5">
          {error && <div className="rounded-2xl bg-[#FDECEC] border border-[#D94848]/35 p-3 text-xs font-semibold text-[#D94848]">{error}</div>}
          {message && <div className="rounded-2xl bg-[#E8F5EF] border border-[#16845B]/30 p-3 text-xs font-semibold text-[#16845B]">{message}</div>}

          <form onSubmit={handleRequest} className="space-y-3">
            <div>
              <Label htmlFor="fp-email">Account Email</Label>
              <Input id="fp-email" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" />
            </div>
            <Button type="submit" className="w-full" disabled={busy}>Request Reset Token</Button>
          </form>

          {resetToken && (
            <form onSubmit={handleReset} className="space-y-3 border-t border-[#E9E7DD] pt-4">
              <p className="text-xs text-[#747B8B]">
                Local development mode populated your one-time reset token below. Choose a new password (min 8 characters).
              </p>
              <div>
                <Label htmlFor="fp-token">Reset Token</Label>
                <Input id="fp-token" value={resetToken} onChange={(e) => setResetToken(e.target.value)} />
              </div>
              <div>
                <Label htmlFor="fp-pw">New Password</Label>
                <Input id="fp-pw" type="password" minLength={8} required value={newPassword} onChange={(e) => setNewPassword(e.target.value)} />
              </div>
              <Button type="submit" variant="soft" className="w-full" disabled={busy}>
                Update Password
              </Button>
            </form>
          )}

          <p className="text-center text-xs text-[#747B8B]">
            <Link href="/login" className="font-semibold text-[#0047FF] hover:underline">Back to sign in</Link>
          </p>
        </div>
      </div>
    </div>
  );
}

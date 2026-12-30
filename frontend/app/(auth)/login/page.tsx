"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowRight, Lock } from "lucide-react";
import { Logo } from "@/components/layout/Logo";
import { Button } from "@/components/ui/button";
import { Input, Label } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/hooks/useToast";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
});
type LoginValues = z.infer<typeof loginSchema>;

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const toast = useToast();
  const [serverError, setServerError] = useState("");

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginValues>({ resolver: zodResolver(loginSchema) });

  const onSubmit = async (values: LoginValues) => {
    setServerError("");
    try {
      const res = await login(values.email, values.password);
      toast.success("Welcome back!", "Redirecting to your learning workspace.");
      if (res.role === "admin") router.push("/admin");
      else if (!res.onboardingCompleted) router.push("/onboarding");
      else router.push("/dashboard");
    } catch (err) {
      setServerError(err instanceof Error ? err.message : "Could not sign in.");
    }
  };

  return (
    <div className="min-h-screen graph-paper-bg flex flex-col justify-center items-center px-4 py-12">
      <div className="w-full max-w-md space-y-6">
        <div className="text-center space-y-3">
          <div className="flex justify-center">
            <Logo href="/" />
          </div>
          <h1 className="font-[var(--font-display)] text-3xl font-extrabold text-[#15213D]">
            Sign in to LearnPath AI
          </h1>
          <p className="text-sm text-[#747B8B]">
            Continue your personalized study path, quizzes, and AI tutor sessions.
          </p>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="lp-card p-6 sm:p-8 space-y-4">
          <Badge variant="electric">
            <Lock className="h-3.5 w-3.5" />
            Secure Session
          </Badge>

          {serverError && (
            <div role="alert" className="rounded-2xl border border-[#D94848]/35 bg-[#FDECEC] px-4 py-3 text-xs font-semibold text-[#D94848]">
              {serverError}
            </div>
          )}

          <div>
            <Label htmlFor="email">Email Address</Label>
            <Input id="email" type="email" autoComplete="email" placeholder="student@university.edu" {...register("email")} />
            {errors.email && <p className="mt-1 text-xs text-[#D94848]">{errors.email.message}</p>}
          </div>

          <div>
            <div className="flex items-center justify-between mb-1.5">
              <Label htmlFor="password" className="mb-0">Password</Label>
              <Link href="/forgot-password" className="text-xs font-semibold text-[#0047FF] hover:underline">
                Forgot password?
              </Link>
            </div>
            <Input id="password" type="password" autoComplete="current-password" placeholder="Enter your password" {...register("password")} />
            {errors.password && <p className="mt-1 text-xs text-[#D94848]">{errors.password.message}</p>}
          </div>

          <Button type="submit" size="lg" className="w-full" disabled={isSubmitting}>
            {isSubmitting ? "Signing in…" : "Sign In"}
            <ArrowRight className="h-4 w-4" />
          </Button>

          <p className="text-center text-xs text-[#747B8B] pt-1">
            New to LearnPath AI?{" "}
            <Link href="/register" className="font-semibold text-[#0047FF] hover:underline">
              Create an account
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}

"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { zodResolver } from "@hookform/resolvers/zod";
import { ArrowRight, Sparkles } from "lucide-react";
import { Logo } from "@/components/layout/Logo";
import { Button } from "@/components/ui/button";
import { Input, Label, SelectField } from "@/components/ui/input";
import { Badge } from "@/components/ui/badge";
import { useAuth } from "@/hooks/useAuth";
import { useToast } from "@/hooks/useToast";

const registerSchema = z.object({
  name: z.string().min(2, "Enter your full name").max(120),
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(8, "Password must be at least 8 characters"),
  role: z.enum(["student", "educator"]),
});
type RegisterValues = z.infer<typeof registerSchema>;

export default function RegisterPage() {
  const { register: registerUser } = useAuth();
  const router = useRouter();
  const toast = useToast();
  const [serverError, setServerError] = useState("");

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: { role: "student" },
  });

  const onSubmit = async (values: RegisterValues) => {
    setServerError("");
    try {
      await registerUser(values.name, values.email, values.password, values.role);
      toast.success("Account created!", "Let's personalize your learning profile.");
      router.push("/onboarding");
    } catch (err) {
      setServerError(err instanceof Error ? err.message : "Could not create account.");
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
            Start learning smarter
          </h1>
          <p className="text-sm text-[#747B8B]">
            Create your free LearnPath AI workspace in seconds.
          </p>
        </div>

        <form onSubmit={handleSubmit(onSubmit)} className="lp-card p-6 sm:p-8 space-y-4">
          <Badge variant="electric">
            <Sparkles className="h-3.5 w-3.5" />
            Personalized Account
          </Badge>

          {serverError && (
            <div role="alert" className="rounded-2xl border border-[#D94848]/35 bg-[#FDECEC] px-4 py-3 text-xs font-semibold text-[#D94848]">
              {serverError}
            </div>
          )}

          <div>
            <Label htmlFor="name">Full Name</Label>
            <Input id="name" placeholder="Aarav Sharma" autoComplete="name" {...register("name")} />
            {errors.name && <p className="mt-1 text-xs text-[#D94848]">{errors.name.message}</p>}
          </div>

          <div>
            <Label htmlFor="email">Email Address</Label>
            <Input id="email" type="email" placeholder="you@example.com" autoComplete="email" {...register("email")} />
            {errors.email && <p className="mt-1 text-xs text-[#D94848]">{errors.email.message}</p>}
          </div>

          <div>
            <Label htmlFor="password">Password</Label>
            <Input id="password" type="password" placeholder="At least 8 characters" autoComplete="new-password" {...register("password")} />
            {errors.password && <p className="mt-1 text-xs text-[#D94848]">{errors.password.message}</p>}
          </div>

          <div>
            <Label htmlFor="role">Account Type</Label>
            <SelectField id="role" {...register("role")}>
              <option value="student">Student / Self-Learner</option>
              <option value="educator">Educator</option>
            </SelectField>
          </div>

          <Button type="submit" size="lg" className="w-full" disabled={isSubmitting}>
            {isSubmitting ? "Creating account…" : "Create Account"}
            <ArrowRight className="h-4 w-4" />
          </Button>

          <p className="text-center text-xs text-[#747B8B] pt-1">
            Already have an account?{" "}
            <Link href="/login" className="font-semibold text-[#0047FF] hover:underline">
              Sign in
            </Link>
          </p>
        </form>
      </div>
    </div>
  );
}

"use client";

import React, { useState } from "react";
import {
  BarChart3,
  Building2,
  ChevronDown,
  ChevronUp,
  Eye,
  EyeOff,
  Lock,
  Mail,
  ShieldCheck,
  Sparkles,
  User as UserIcon,
} from "lucide-react";
import { useAuth } from "@/components/layout/AuthContext";

const DEMO_ACCOUNTS = [
  { label: "Admin", email: "admin@resolveiq.ai", pw: "Admin@123", desc: "Full access & settings" },
  { label: "Manager", email: "manager@resolveiq.ai", pw: "Manager@123", desc: "All tickets & analytics" },
  { label: "Agent", email: "agent@resolveiq.ai", pw: "Agent@123", desc: "Triage & resolve tickets" },
  { label: "Analyst", email: "analyst@resolveiq.ai", pw: "Analyst@123", desc: "NLP metrics & reports" },
];

export default function LoginPage() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<"signin" | "signup">("signin");
  const [fullName, setFullName] = useState("");
  const [orgName, setOrgName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPw, setShowPw] = useState(false);
  const [showDemo, setShowDemo] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const switchMode = (next: "signin" | "signup") => {
    setMode(next);
    setError(null);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);

    if (mode === "signup") {
      if (fullName.trim().length < 2) {
        setError("Please enter your full name.");
        return;
      }
      if (!email.trim()) {
        setError("Please enter your work email address.");
        return;
      }
      if (password.length < 8) {
        setError("Password must be at least 8 characters long.");
        return;
      }
    } else if (!email.trim() || !password) {
      setError("Please enter both your email address and password.");
      return;
    }

    setSubmitting(true);
    try {
      if (mode === "signin") {
        await login(email.trim(), password);
      } else {
        await register({
          full_name: fullName.trim(),
          email: email.trim(),
          password,
          organization_name: orgName.trim() || undefined,
        });
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : mode === "signin"
          ? "Unable to sign in."
          : "Unable to create account."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const quickFill = (acc: (typeof DEMO_ACCOUNTS)[number]) => {
    setMode("signin");
    setEmail(acc.email);
    setPassword(acc.pw);
    setError(null);
  };

  return (
    <div className="min-h-screen flex bg-slate-50">
      {/* Left Brand Panel */}
      <div className="hidden lg:flex lg:w-[48%] bg-slate-900 text-white p-14 xl:p-16 flex-col justify-between relative overflow-hidden">
        <div className="absolute inset-0 bg-[radial-gradient(circle_at_top_right,rgba(37,99,235,0.24),transparent_55%)]" />
        <div className="relative z-10 max-w-xl">
          <div className="flex items-center gap-3.5 mb-14">
            <div className="h-11 w-11 rounded-xl bg-blue-600 flex items-center justify-center font-bold text-xl shadow-sm">
              R
            </div>
            <div>
              <div className="text-2xl font-semibold tracking-tight">ResolveIQ</div>
              <div className="text-sm text-slate-400">
                Customer Support Intelligence Platform
              </div>
            </div>
          </div>

          <h2 className="text-4xl font-semibold tracking-tight leading-tight">
            Intelligent triage for high-volume support teams.
          </h2>
          <p className="mt-5 text-base text-slate-300 leading-relaxed">
            Classify incoming complaints, predict priority, analyze customer
            sentiment, extract entities, and surface similar historical tickets
            with explainable local NLP models.
          </p>

          <div className="mt-12 space-y-6">
            <div className="flex items-start gap-4">
              <div className="p-2.5 rounded-lg bg-slate-800 text-blue-400 shrink-0">
                <Sparkles className="h-5 w-5" />
              </div>
              <div>
                <div className="text-base font-medium text-white">
                  Explainable TF-IDF + Logistic Regression
                </div>
                <div className="text-sm text-slate-400 mt-1">
                  Every prediction includes confidence bands and contributing text features.
                </div>
              </div>
            </div>
            <div className="flex items-start gap-4">
              <div className="p-2.5 rounded-lg bg-slate-800 text-emerald-400 shrink-0">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <div>
                <div className="text-base font-medium text-white">
                  Private isolated workspaces &amp; RBAC
                </div>
                <div className="text-sm text-slate-400 mt-1">
                  Every organization gets its own isolated ticket queue, categories, and audit history.
                </div>
              </div>
            </div>
            <div className="flex items-start gap-4">
              <div className="p-2.5 rounded-lg bg-slate-800 text-amber-400 shrink-0">
                <BarChart3 className="h-5 w-5" />
              </div>
              <div>
                <div className="text-base font-medium text-white">
                  Live PostgreSQL operational analytics
                </div>
                <div className="text-sm text-slate-400 mt-1">
                  Real-time ticket volume, sentiment, SLA resolution, and agent workload.
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="relative z-10 text-xs text-slate-400">
          ResolveIQ v1.0 · Local NLP &amp; ML Inference · Zero External LLM Dependency
        </div>
      </div>

      {/* Right Auth Card */}
      <div className="flex-1 flex items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-lg">
          <div className="lg:hidden flex items-center gap-3 mb-8">
            <div className="h-10 w-10 rounded-lg bg-blue-600 flex items-center justify-center text-white font-bold text-lg">
              R
            </div>
            <span className="text-xl font-semibold text-slate-900">ResolveIQ</span>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-9 sm:p-10">
            {/* Mode Switcher */}
            <div className="grid grid-cols-2 p-1 rounded-xl bg-slate-100 mb-7">
              <button
                type="button"
                onClick={() => switchMode("signin")}
                className={`py-2 text-sm font-semibold rounded-lg transition-colors ${
                  mode === "signin"
                    ? "bg-white text-slate-900 shadow-sm"
                    : "text-slate-500 hover:text-slate-700"
                }`}
              >
                Sign in
              </button>
              <button
                type="button"
                onClick={() => switchMode("signup")}
                className={`py-2 text-sm font-semibold rounded-lg transition-colors ${
                  mode === "signup"
                    ? "bg-white text-slate-900 shadow-sm"
                    : "text-slate-500 hover:text-slate-700"
                }`}
              >
                Create account
              </button>
            </div>

            <h1 className="text-2xl font-semibold text-slate-900 tracking-tight">
              {mode === "signin" ? "Welcome back" : "Create your workspace"}
            </h1>
            <p className="text-sm text-slate-500 mt-1.5">
              {mode === "signin"
                ? "Sign in with your email and password to access ResolveIQ."
                : "Get your own isolated customer support intelligence workspace in seconds."}
            </p>

            {error && (
              <div className="mt-5 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
                {error}
              </div>
            )}

            <form onSubmit={handleSubmit} className="mt-6 space-y-4">
              {mode === "signup" && (
                <>
                  <div>
                    <label className="block text-sm font-medium text-slate-700 mb-1.5">
                      Full name
                    </label>
                    <div className="relative">
                      <UserIcon className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                      <input
                        type="text"
                        value={fullName}
                        onChange={(e) => setFullName(e.target.value)}
                        placeholder="Alex Morgan"
                        className="w-full pl-10 pr-4 py-2.5 text-sm rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                        autoComplete="name"
                      />
                    </div>
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-slate-700 mb-1.5">
                      Company / Workspace name <span className="text-slate-400 font-normal">(optional)</span>
                    </label>
                    <div className="relative">
                      <Building2 className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                      <input
                        type="text"
                        value={orgName}
                        onChange={(e) => setOrgName(e.target.value)}
                        placeholder="Acme Support"
                        className="w-full pl-10 pr-4 py-2.5 text-sm rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                        autoComplete="organization"
                      />
                    </div>
                  </div>
                </>
              )}

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">
                  Email address
                </label>
                <div className="relative">
                  <Mail className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@company.com"
                    className="w-full pl-10 pr-4 py-2.5 text-sm rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                    autoComplete="email"
                  />
                </div>
              </div>

              <div>
                <label className="block text-sm font-medium text-slate-700 mb-1.5">
                  Password
                </label>
                <div className="relative">
                  <Lock className="h-4 w-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
                  <input
                    type={showPw ? "text" : "password"}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder={
                      mode === "signup" ? "At least 8 characters" : "Enter your password"
                    }
                    className="w-full pl-10 pr-11 py-2.5 text-sm rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-blue-500"
                    autoComplete={mode === "signup" ? "new-password" : "current-password"}
                  />
                  <button
                    type="button"
                    onClick={() => setShowPw(!showPw)}
                    className="absolute right-3.5 top-1/2 -translate-y-1/2 text-slate-400 hover:text-slate-600"
                    aria-label={showPw ? "Hide password" : "Show password"}
                  >
                    {showPw ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                  </button>
                </div>
              </div>

              <button
                type="submit"
                disabled={submitting}
                className="w-full py-3 px-4 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-sm font-semibold transition-colors shadow-sm mt-2"
              >
                {submitting
                  ? mode === "signin"
                    ? "Signing in..."
                    : "Creating workspace..."
                  : mode === "signin"
                  ? "Sign in"
                  : "Create account"}
              </button>
            </form>

            {/* Optional collapsible demo sandbox */}
            <div className="mt-6 pt-5 border-t border-slate-200">
              <button
                type="button"
                onClick={() => setShowDemo(!showDemo)}
                className="w-full flex items-center justify-between text-xs font-medium text-slate-500 hover:text-slate-700 transition-colors"
              >
                <span>Or explore with a sample demo account</span>
                {showDemo ? (
                  <ChevronUp className="h-4 w-4" />
                ) : (
                  <ChevronDown className="h-4 w-4" />
                )}
              </button>

              {showDemo && (
                <div className="grid grid-cols-2 gap-2.5 mt-3">
                  {DEMO_ACCOUNTS.map((acc) => (
                    <button
                      key={acc.email}
                      type="button"
                      onClick={() => quickFill(acc)}
                      className="text-left p-2.5 rounded-lg border border-slate-200 hover:border-blue-300 hover:bg-blue-50/50 transition-colors"
                    >
                      <div className="text-xs font-semibold text-slate-900">
                        {acc.label}
                      </div>
                      <div className="text-[11px] text-slate-500 truncate mt-0.5">
                        {acc.desc}
                      </div>
                    </button>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

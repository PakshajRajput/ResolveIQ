import React from "react";
import { cn } from "@/lib/utils";

export function PriorityBadge({ priority }: { priority: string }) {
  const styles: Record<string, string> = {
    Critical: "bg-red-50 text-red-700 border-red-200",
    High: "bg-orange-50 text-orange-700 border-orange-200",
    Medium: "bg-amber-50 text-amber-700 border-amber-200",
    Low: "bg-slate-100 text-slate-700 border-slate-200",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 px-2 py-0.5 rounded-md text-xs font-medium border",
        styles[priority] || styles.Medium
      )}
    >
      <span
        className={cn(
          "h-1.5 w-1.5 rounded-full",
          priority === "Critical" && "bg-red-600",
          priority === "High" && "bg-orange-500",
          priority === "Medium" && "bg-amber-500",
          priority === "Low" && "bg-slate-400"
        )}
      />
      {priority}
    </span>
  );
}

export function SentimentBadge({ sentiment }: { sentiment?: string | null }) {
  const val = sentiment || "Neutral";
  const styles: Record<string, string> = {
    Positive: "bg-emerald-50 text-emerald-700 border-emerald-200",
    Neutral: "bg-slate-100 text-slate-600 border-slate-200",
    Negative: "bg-rose-50 text-rose-700 border-rose-200",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium border",
        styles[val] || styles.Neutral
      )}
    >
      {val}
    </span>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    New: "bg-blue-50 text-blue-700 border-blue-200",
    Open: "bg-sky-50 text-sky-700 border-sky-200",
    "In Progress": "bg-indigo-50 text-indigo-700 border-indigo-200",
    "Waiting for Customer": "bg-amber-50 text-amber-700 border-amber-200",
    Escalated: "bg-red-50 text-red-700 border-red-200",
    Resolved: "bg-emerald-50 text-emerald-700 border-emerald-200",
    Closed: "bg-slate-100 text-slate-600 border-slate-200",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium border whitespace-nowrap",
        styles[status] || styles.Open
      )}
    >
      {status}
    </span>
  );
}

export function ConfidenceBandBadge({
  band,
  score,
}: {
  band?: "high" | "medium" | "low" | string | null;
  score?: number | null;
}) {
  const b = band || "medium";
  const styles: Record<string, string> = {
    high: "bg-emerald-50 text-emerald-700 border-emerald-200",
    medium: "bg-amber-50 text-amber-700 border-amber-200",
    low: "bg-red-50 text-red-700 border-red-200",
  };
  const label =
    b === "high"
      ? "High conf."
      : b === "low"
      ? "Review required"
      : "Med conf.";
  return (
    <span
      className={cn(
        "inline-flex items-center px-2 py-0.5 rounded-md text-xs font-medium border whitespace-nowrap",
        styles[b] || styles.medium
      )}
    >
      {score !== null && score !== undefined
        ? `${Math.round(score * 100)}% · ${label}`
        : label}
    </span>
  );
}

export function EntityBadge({ label }: { label: string }) {
  const styles: Record<string, string> = {
    EMAIL: "bg-sky-50 text-sky-700 border-sky-200",
    PHONE: "bg-cyan-50 text-cyan-700 border-cyan-200",
    IDENTIFIER: "bg-indigo-50 text-indigo-700 border-indigo-200",
    PRODUCT: "bg-violet-50 text-violet-700 border-violet-200",
    ORGANIZATION: "bg-emerald-50 text-emerald-700 border-emerald-200",
    AMOUNT: "bg-amber-50 text-amber-700 border-amber-200",
    DATE: "bg-slate-100 text-slate-700 border-slate-200",
    PERSON: "bg-pink-50 text-pink-700 border-pink-200",
    LOCATION: "bg-teal-50 text-teal-700 border-teal-200",
  };
  return (
    <span
      className={cn(
        "inline-flex items-center px-1.5 py-0.5 rounded text-[10px] font-semibold uppercase tracking-wide border",
        styles[label] || "bg-slate-100 text-slate-700 border-slate-200"
      )}
    >
      {label}
    </span>
  );
}

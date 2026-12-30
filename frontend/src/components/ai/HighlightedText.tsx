"use client";

import React from "react";
import type { EntitySpan } from "@/types";
import { cn } from "@/lib/utils";

const HIGHLIGHT_CLASSES: Record<string, string> = {
  EMAIL: "bg-sky-100 text-sky-900 border-sky-300",
  PHONE: "bg-cyan-100 text-cyan-900 border-cyan-300",
  IDENTIFIER: "bg-indigo-100 text-indigo-900 border-indigo-300",
  PRODUCT: "bg-violet-100 text-violet-900 border-violet-300",
  ORGANIZATION: "bg-emerald-100 text-emerald-900 border-emerald-300",
  AMOUNT: "bg-amber-100 text-amber-900 border-amber-300",
  DATE: "bg-slate-200 text-slate-900 border-slate-300",
  PERSON: "bg-pink-100 text-pink-900 border-pink-300",
  LOCATION: "bg-teal-100 text-teal-900 border-teal-300",
};

export function HighlightedText({
  text,
  entities,
}: {
  text: string;
  entities?: EntitySpan[] | null;
}) {
  if (!entities || entities.length === 0) {
    return <p className="text-sm text-slate-700 leading-relaxed whitespace-pre-wrap">{text}</p>;
  }

  const sorted = [...entities]
    .filter((e) => e.start >= 0 && e.end <= text.length && e.start < e.end)
    .sort((a, b) => a.start - b.start);

  const nodes: React.ReactNode[] = [];
  let cursor = 0;

  sorted.forEach((ent, idx) => {
    if (ent.start < cursor) return;
    if (ent.start > cursor) {
      nodes.push(<span key={`t-${idx}`}>{text.slice(cursor, ent.start)}</span>);
    }
    nodes.push(
      <mark
        key={`e-${idx}`}
        title={ent.label}
        className={cn(
          "px-1 py-0.5 rounded border text-[13px] font-medium mx-0.5",
          HIGHLIGHT_CLASSES[ent.label] || "bg-slate-200 text-slate-900 border-slate-300"
        )}
      >
        {text.slice(ent.start, ent.end)}
        <span className="ml-1 text-[9px] uppercase opacity-70 font-semibold">
          {ent.label}
        </span>
      </mark>
    );
    cursor = ent.end;
  });

  if (cursor < text.length) {
    nodes.push(<span key="tail">{text.slice(cursor)}</span>);
  }

  return <p className="text-sm text-slate-700 leading-relaxed whitespace-pre-wrap">{nodes}</p>;
}

"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Cpu, Loader2, Sparkles, AlertTriangle } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { HighlightedText } from "@/components/ai/HighlightedText";
import {
  ConfidenceBandBadge,
  EntityBadge,
  PriorityBadge,
  SentimentBadge,
} from "@/components/ui/Badges";
import { ErrorState } from "@/components/ui/States";
import { apiRequest } from "@/lib/api";
import type { TriageResult } from "@/types";

const SAMPLES = [
  {
    label: "Billing Duplicate Charge",
    subject: "Double charged on my Pro Plan subscription",
    description:
      "I noticed two identical charges of $149.00 on my statement on 2026-12-18. Reference INV-48210. Please reverse the duplicate charge immediately via Stripe. Contact me at john.doe@example.com or +1-555-392-1180.",
  },
  {
    label: "Production API Outage",
    subject: "API v2 returning 500 Internal Server Error",
    description:
      "Our entire production team at Acme Corp. is locked out due to a complete service outage. API v2 requests time out with HTTP 500 errors since 2026-12-20. Emergency escalation needed!",
  },
  {
    label: "Feature Request",
    subject: "Add Slack notifications for escalations",
    description:
      "Our team loves using ResolveIQ every day! It would be wonderful if you could add native Slack notifications when a critical ticket is escalated so our managers respond faster.",
  },
];

export default function TriagePlaygroundPage() {
  const [subject, setSubject] = useState("");
  const [description, setDescription] = useState("");
  const [result, setResult] = useState<TriageResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const runTriage = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!subject.trim() || !description.trim()) {
      setError("Please enter both a ticket subject and description.");
      return;
    }
    setLoading(true);
    try {
      const res = await apiRequest<TriageResult>("/nlp/predict", {
        method: "POST",
        body: JSON.stringify({
          subject: subject.trim(),
          description: description.trim(),
          top_k_similar: 5,
        }),
      });
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Prediction failed.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AppShell
      title="AI Triage Playground"
      subtitle="Test live NLP classification, priority prediction, sentiment, NER, and similar ticket discovery"
    >
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Input Form */}
        <div className="lg:col-span-5 space-y-4">
          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <h2 className="text-sm font-semibold text-slate-900 mb-1">
              Test Ticket Input
            </h2>
            <p className="text-xs text-slate-500 mb-4">
              Runs locally against trained TF-IDF + ML models, VADER sentiment, and cosine similarity.
            </p>

            <div className="flex flex-wrap gap-1.5 mb-4">
              {SAMPLES.map((s) => (
                <button
                  key={s.label}
                  type="button"
                  onClick={() => {
                    setSubject(s.subject);
                    setDescription(s.description);
                    setResult(null);
                  }}
                  className="px-2.5 py-1 rounded-md border border-slate-200 bg-slate-50 hover:bg-blue-50 hover:border-blue-200 text-[11px] font-medium text-slate-700 transition-colors"
                >
                  {s.label}
                </button>
              ))}
            </div>

            <form onSubmit={runTriage} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  Ticket Subject
                </label>
                <input
                  value={subject}
                  onChange={(e) => setSubject(e.target.value)}
                  placeholder="Enter a short summary of the issue"
                  className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  Ticket Description
                </label>
                <textarea
                  rows={7}
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Paste the customer's full complaint..."
                  className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500"
                />
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full inline-flex items-center justify-center gap-2 py-2.5 px-4 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-sm font-medium transition-colors"
              >
                {loading ? (
                  <>
                    <Loader2 className="h-4 w-4 animate-spin" />
                    Analyzing with NLP pipeline...
                  </>
                ) : (
                  <>
                    <Sparkles className="h-4 w-4" />
                    Run AI Triage
                  </>
                )}
              </button>
            </form>
          </div>
        </div>

        {/* Output Panel */}
        <div className="lg:col-span-7 space-y-5">
          {error && <ErrorState message={error} />}

          {!result && !loading && !error && (
            <div className="bg-white rounded-xl border border-dashed border-slate-300 p-12 text-center">
              <Sparkles className="h-8 w-8 text-blue-500 mx-auto mb-3 opacity-80" />
              <h3 className="text-sm font-semibold text-slate-900">Ready to analyze a ticket</h3>
              <p className="text-xs text-slate-500 mt-1 max-w-sm mx-auto">
                Enter a ticket subject and description on the left, or pick a sample template to see live predictions and explanations.
              </p>
            </div>
          )}

          {result && (
            <>
              <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-2 pb-4 border-b border-slate-100">
                  <div>
                    <div className="text-xs text-slate-500">Predicted Category</div>
                    <div className="text-xl font-bold text-slate-900">{result.predicted_category}</div>
                    <div className="text-xs text-slate-500 mt-0.5">
                      Recommended Dept: <span className="font-medium text-slate-700">{result.recommended_department}</span>
                    </div>
                  </div>
                  <div className="flex flex-col items-end gap-1.5">
                    <ConfidenceBandBadge band={result.confidence_band} score={result.category_confidence} />
                    <span className="text-[11px] font-mono text-slate-400">Model {result.model_version} · lang: {result.language}</span>
                  </div>
                </div>

                {!result.is_supported_language && (
                  <div className="flex items-center gap-2 p-3 rounded-lg bg-amber-50 border border-amber-200 text-xs text-amber-800">
                    <AlertTriangle className="h-4 w-4 shrink-0" />
                    Unsupported language detected ({result.language}). Mandatory human review recommended.
                  </div>
                )}

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                  <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200">
                    <div className="text-[11px] text-slate-500 mb-1.5">Priority Prediction</div>
                    <div className="flex items-center gap-2">
                      <PriorityBadge priority={result.predicted_priority} />
                      <span className="text-xs font-semibold text-slate-700">
                        {Math.round(result.priority_confidence * 100)}% confidence
                      </span>
                    </div>
                  </div>
                  <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200">
                    <div className="text-[11px] text-slate-500 mb-1.5">Sentiment (VADER)</div>
                    <div className="flex items-center gap-2 mb-1">
                      <SentimentBadge sentiment={result.sentiment.label} />
                      <span className="text-xs font-mono text-slate-700">
                        compound: {result.sentiment.compound.toFixed(3)}
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-500">{result.sentiment.interpretation}</p>
                  </div>
                </div>

                {/* Probability Bars */}
                <div>
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-2">
                    Category Class Probabilities
                  </div>
                  <div className="space-y-2">
                    {Object.entries(result.category_probabilities).map(([cat, prob]) => (
                      <div key={cat} className="space-y-0.5">
                        <div className="flex justify-between text-xs">
                          <span className="text-slate-700 font-medium">{cat}</span>
                          <span className="font-mono text-slate-500">{(prob * 100).toFixed(1)}%</span>
                        </div>
                        <div className="h-1.5 rounded-full bg-slate-100 overflow-hidden">
                          <div
                            className="h-full rounded-full bg-blue-600"
                            style={{ width: `${Math.max(prob * 100, 1)}%` }}
                          />
                        </div>
                      </div>
                    ))}
                  </div>
                </div>

                {/* Explanation & Features */}
                {result.top_features.length > 0 && (
                  <div className="pt-3 border-t border-slate-100">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-2">
                      Feature-Level Model Explanation (Logistic Regression)
                    </div>
                    <div className="grid grid-cols-2 gap-2">
                      {result.top_features.map((f) => (
                        <div
                          key={f.feature}
                          className="flex items-center justify-between px-2.5 py-1.5 rounded bg-slate-50 border border-slate-200 text-xs"
                        >
                          <span className="font-mono text-slate-700 truncate">{f.feature}</span>
                          <span
                            className={`font-mono font-semibold ml-2 ${
                              f.contribution >= 0 ? "text-emerald-600" : "text-rose-600"
                            }`}
                          >
                            {f.contribution >= 0 ? "+" : ""}
                            {f.contribution.toFixed(3)}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Highlighted Description & Entities */}
                <div className="pt-3 border-t border-slate-100 space-y-3">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Named Entities Highlighted
                  </div>
                  <div className="p-3.5 rounded-lg bg-slate-50 border border-slate-200">
                    <HighlightedText text={description} entities={result.entities} />
                  </div>
                  {result.entities.length > 0 && (
                    <div className="flex flex-wrap gap-2">
                      {result.entities.map((e, i) => (
                        <span
                          key={`${e.label}-${i}`}
                          className="inline-flex items-center gap-1.5 px-2 py-1 rounded-md border border-slate-200 bg-white text-xs"
                        >
                          <EntityBadge label={e.label} />
                          <span className="font-medium text-slate-800">{e.text}</span>
                        </span>
                      ))}
                    </div>
                  )}
                </div>

                {/* Keywords */}
                {result.keywords.length > 0 && (
                  <div className="pt-3 border-t border-slate-100">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-2">
                      Keywords
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {result.keywords.map((kw) => (
                        <span key={kw} className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-xs font-medium">
                          {kw}
                        </span>
                      ))}
                    </div>
                  </div>
                )}
              </div>

              {/* Similar Tickets */}
              <div className="bg-white rounded-xl border border-slate-200 p-6">
                <div className="flex items-center gap-2 mb-3">
                  <Cpu className="h-4 w-4 text-slate-500" />
                  <h3 className="text-sm font-semibold text-slate-900">
                    Top Similar Historical Tickets (TF-IDF Cosine Similarity)
                  </h3>
                </div>
                {result.similar_tickets.length === 0 ? (
                  <p className="text-xs text-slate-500">No closely matching historical tickets found.</p>
                ) : (
                  <div className="space-y-2.5">
                    {result.similar_tickets.map((s) => (
                      <Link
                        key={s.id}
                        href={`/tickets/${s.id}`}
                        className="flex items-center justify-between gap-3 p-3 rounded-lg border border-slate-200 hover:border-blue-300 hover:bg-blue-50/30 transition-colors"
                      >
                        <div className="min-w-0">
                          <div className="flex items-center gap-2">
                            <span className="font-mono text-xs text-slate-500">{s.ticket_number}</span>
                            <span className="text-xs font-semibold text-slate-900 truncate">{s.subject}</span>
                          </div>
                          <div className="text-[11px] text-slate-500 mt-0.5">
                            {s.category || "Uncategorized"} · {s.status}
                          </div>
                        </div>
                        <span className="px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 text-[11px] font-semibold shrink-0">
                          {s.similarity_percent}% match
                        </span>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            </>
          )}
        </div>
      </div>
    </AppShell>
  );
}

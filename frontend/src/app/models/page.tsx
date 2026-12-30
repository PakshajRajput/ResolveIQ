"use client";

import React, { useCallback, useEffect, useState } from "react";
import { CheckCircle2, Cpu } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { ErrorState, LoadingState } from "@/components/ui/States";
import { apiRequest } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";
import type { EvaluationReport, ModelMetricEntry } from "@/types";

interface ActiveModelInfo {
  loaded: boolean;
  version: string;
  algorithm: string;
  metadata: Record<string, unknown>;
  feedback_stats: {
    total_reviews: number;
    accepted: number;
    overridden: number;
    agreement_rate_pct: number | null;
  };
}

export default function ModelsPage() {
  const [active, setActive] = useState<ActiveModelInfo | null>(null);
  const [report, setReport] = useState<EvaluationReport | null>(null);
  const [tab, setTab] = useState<"category" | "priority">("category");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [act, ev] = await Promise.all([
        apiRequest<ActiveModelInfo>("/models/active"),
        apiRequest<EvaluationReport>("/models/evaluations"),
      ]);
      setActive(act);
      setReport(ev);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load model intelligence.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const taskData = report?.[tab];
  const selectedModel: ModelMetricEntry | undefined =
    taskData?.models?.find((m) => m.is_selected) || taskData?.models?.[0];

  return (
    <AppShell
      title="Model Intelligence"
      subtitle="Held-out ML evaluation metrics, algorithm comparison, confusion matrices, and human feedback tracking"
    >
      {loading && <LoadingState label="Loading evaluation reports..." />}
      {error && <ErrorState message={error} onRetry={load} />}

      {!loading && !error && active && report && (
        <div className="space-y-6">
          {/* Active Model Summary Cards */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <div className="flex items-center gap-2 text-xs text-slate-500 mb-1">
                <Cpu className="h-3.5 w-3.5 text-blue-600" />
                Production Model
              </div>
              <div className="text-lg font-bold text-slate-900">{active.version}</div>
              <div className="text-xs text-slate-500 truncate">{active.algorithm}</div>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <div className="text-xs text-slate-500 mb-1">Training Dataset</div>
              <div className="text-lg font-bold text-slate-900">{report.dataset_size ?? "—"} rows</div>
              <div className="text-xs text-slate-500">Test split: {report.test_size ?? "—"} rows</div>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <div className="text-xs text-slate-500 mb-1">Human Reviews Logged</div>
              <div className="text-lg font-bold text-slate-900">{active.feedback_stats.total_reviews}</div>
              <div className="text-xs text-slate-500">
                {active.feedback_stats.accepted} accepted · {active.feedback_stats.overridden} overridden
              </div>
            </div>
            <div className="bg-white rounded-xl border border-slate-200 p-4">
              <div className="text-xs text-slate-500 mb-1">Human Agreement Rate</div>
              <div className="text-lg font-bold text-slate-900">
                {active.feedback_stats.agreement_rate_pct !== null
                  ? `${active.feedback_stats.agreement_rate_pct}%`
                  : "—"}
              </div>
              <div className="text-xs text-slate-500">
                Trained {formatDateTime(report.trained_at)}
              </div>
            </div>
          </div>

          {/* Task Switcher */}
          <div className="flex items-center gap-2">
            <button
              onClick={() => setTab("category")}
              className={`px-4 py-2 rounded-lg text-xs font-semibold transition-colors ${
                tab === "category"
                  ? "bg-blue-600 text-white"
                  : "bg-white border border-slate-200 text-slate-700 hover:bg-slate-50"
              }`}
            >
              Category Classification Models
            </button>
            <button
              onClick={() => setTab("priority")}
              className={`px-4 py-2 rounded-lg text-xs font-semibold transition-colors ${
                tab === "priority"
                  ? "bg-blue-600 text-white"
                  : "bg-white border border-slate-200 text-slate-700 hover:bg-slate-50"
              }`}
            >
              Priority Prediction Models
            </button>
          </div>

          {/* Comparison Table */}
          <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-200">
              <h2 className="text-sm font-semibold text-slate-900 capitalize">
                Algorithm Comparison — {tab} Prediction (Held-out Test Set)
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-sm">
                <thead className="bg-slate-50 border-b border-slate-200 text-xs text-slate-500 uppercase">
                  <tr>
                    <th className="py-3 px-4">Algorithm</th>
                    <th className="py-3 px-4">Accuracy</th>
                    <th className="py-3 px-4">Macro Precision</th>
                    <th className="py-3 px-4">Macro Recall</th>
                    <th className="py-3 px-4">Macro-F1</th>
                    <th className="py-3 px-4">Weighted-F1</th>
                    <th className="py-3 px-4">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {taskData?.models?.map((m) => (
                    <tr key={m.algorithm} className={m.is_selected ? "bg-blue-50/40" : ""}>
                      <td className="py-3 px-4 font-semibold text-slate-900">{m.algorithm}</td>
                      <td className="py-3 px-4 font-mono text-xs">{(m.accuracy * 100).toFixed(2)}%</td>
                      <td className="py-3 px-4 font-mono text-xs">{(m.macro_precision * 100).toFixed(2)}%</td>
                      <td className="py-3 px-4 font-mono text-xs">{(m.macro_recall * 100).toFixed(2)}%</td>
                      <td className="py-3 px-4 font-mono text-xs font-bold text-blue-700">{(m.macro_f1 * 100).toFixed(2)}%</td>
                      <td className="py-3 px-4 font-mono text-xs">{(m.weighted_f1 * 100).toFixed(2)}%</td>
                      <td className="py-3 px-4">
                        {m.is_selected ? (
                          <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full bg-emerald-50 text-emerald-700 text-xs font-medium border border-emerald-200">
                            <CheckCircle2 className="h-3 w-3" /> Selected
                          </span>
                        ) : (
                          <span className="text-xs text-slate-400">Benchmark</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Confusion Matrix */}
          {selectedModel && selectedModel.confusion_matrix && (
            <div className="bg-white rounded-xl border border-slate-200 p-5">
              <h2 className="text-sm font-semibold text-slate-900 mb-1">
                Confusion Matrix — {selectedModel.algorithm} ({tab})
              </h2>
              <p className="text-xs text-slate-500 mb-4">
                Rows represent true labels; columns represent predicted labels.
              </p>
              <div className="overflow-x-auto">
                <table className="text-xs border-collapse">
                  <thead>
                    <tr>
                      <th className="p-2 text-left text-slate-400 font-medium">True \ Pred</th>
                      {selectedModel.labels.map((lbl) => (
                        <th key={lbl} className="p-2 text-center font-semibold text-slate-700 min-w-[90px]">
                          {lbl}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {selectedModel.confusion_matrix.map((row, ri) => {
                      const rowMax = Math.max(...row, 1);
                      return (
                        <tr key={ri}>
                          <td className="p-2 font-semibold text-slate-700 whitespace-nowrap">
                            {selectedModel.labels[ri]}
                          </td>
                          {row.map((val, ci) => {
                            const intensity = val / rowMax;
                            const isDiag = ri === ci;
                            return (
                              <td
                                key={ci}
                                className="p-2 text-center font-mono font-semibold border border-white"
                                style={{
                                  backgroundColor: isDiag
                                    ? `rgba(37, 99, 235, ${Math.max(0.15, intensity * 0.85)})`
                                    : val > 0
                                    ? `rgba(244, 63, 94, ${Math.max(0.15, intensity * 0.6)})`
                                    : "#f8fafc",
                                  color: isDiag && intensity > 0.55 ? "#ffffff" : "#0f172a",
                                }}
                              >
                                {val}
                              </td>
                            );
                          })}
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600">
            <strong>Controlled Retraining Policy:</strong> Human feedback overrides are stored in PostgreSQL for auditing and evaluation. They do not automatically retrain production models on API requests; retraining is executed explicitly via the reproducible ML training pipeline (<code className="bg-white px-1 py-0.5 rounded border border-slate-200">python -m app.ml.training.train_models</code>).
          </div>
        </div>
      )}
    </AppShell>
  );
}

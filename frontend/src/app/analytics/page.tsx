"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Download } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "@/components/layout/AppShell";
import { ErrorState, LoadingState } from "@/components/ui/States";
import { apiRequest, getApiBaseUrl, getStoredToken } from "@/lib/api";
import type { Category } from "@/types";

const COLORS = ["#2563eb", "#7c3aed", "#0891b2", "#059669", "#d97706", "#dc2626"];

interface CatStat {
  name: string;
  count: number;
  avg_resolution_hours: number;
  negative_pct: number;
}
interface SimpleCount {
  name: string;
  count: number;
}
interface TrendPoint {
  date: string;
  created: number;
  resolved: number;
  negative: number;
}

export default function AnalyticsPage() {
  const [days, setDays] = useState("30");
  const [category, setCategory] = useState("");
  const [priority, setPriority] = useState("");
  const [categoriesList, setCategoriesList] = useState<Category[]>([]);

  const [catData, setCatData] = useState<CatStat[]>([]);
  const [priData, setPriData] = useState<SimpleCount[]>([]);
  const [sentData, setSentData] = useState<SimpleCount[]>([]);
  const [trendData, setTrendData] = useState<TrendPoint[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiRequest<Category[]>("/categories").then(setCategoriesList).catch(() => {});
  }, []);

  const loadAnalytics = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const qs = new URLSearchParams();
      if (days) qs.set("days", days);
      if (category) qs.set("category", category);
      if (priority) qs.set("priority", priority);
      const q = qs.toString() ? `?${qs.toString()}` : "";

      const [cats, pris, sents, tr] = await Promise.all([
        apiRequest<CatStat[]>(`/analytics/categories${q}`),
        apiRequest<SimpleCount[]>(`/analytics/priorities${q}`),
        apiRequest<SimpleCount[]>(`/analytics/sentiment${q}`),
        apiRequest<TrendPoint[]>(`/analytics/trends${q}`),
      ]);
      setCatData(cats);
      setPriData(pris);
      setSentData(sents);
      setTrendData(tr);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load analytics.");
    } finally {
      setLoading(false);
    }
  }, [days, category, priority]);

  useEffect(() => {
    loadAnalytics();
  }, [loadAnalytics]);

  const handleExport = async () => {
    const token = getStoredToken();
    const qs = new URLSearchParams();
    if (category) qs.set("category", category);
    if (priority) qs.set("priority", priority);
    const url = `${getApiBaseUrl()}/analytics/export?${qs.toString()}`;
    const res = await fetch(url, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) return;
    const blob = await res.blob();
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "resolveiq_analytics_export.csv";
    a.click();
    URL.revokeObjectURL(a.href);
  };

  return (
    <AppShell
      title="Analytics & Business Intelligence"
      subtitle="Interactive operational reporting backed by live PostgreSQL aggregations"
      actions={
        <button
          onClick={handleExport}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-xs font-medium text-slate-700"
        >
          <Download className="h-3.5 w-3.5" />
          Export CSV
        </button>
      }
    >
      {/* Interactive Filters */}
      <div className="bg-white rounded-xl border border-slate-200 p-4 mb-6 flex flex-wrap items-center gap-3">
        <select
          value={days}
          onChange={(e) => setDays(e.target.value)}
          className="px-3 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
        >
          <option value="7">Last 7 days</option>
          <option value="30">Last 30 days</option>
          <option value="90">Last 90 days</option>
          <option value="365">Last 12 months</option>
        </select>
        <select
          value={category}
          onChange={(e) => setCategory(e.target.value)}
          className="px-3 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
        >
          <option value="">All Categories</option>
          {categoriesList.map((c) => (
            <option key={c.id} value={c.name}>{c.name}</option>
          ))}
        </select>
        <select
          value={priority}
          onChange={(e) => setPriority(e.target.value)}
          className="px-3 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
        >
          <option value="">All Priorities</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
        </select>
      </div>

      {loading && <LoadingState label="Aggregating analytics..." />}
      {error && <ErrorState message={error} onRetry={loadAnalytics} />}

      {!loading && !error && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-5">
            <h2 className="text-sm font-semibold text-slate-900 mb-1">Daily Ticket Trends</h2>
            <p className="text-xs text-slate-500 mb-4">Created vs. resolved vs. negative sentiment volume</p>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={trendData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11, fill: "#64748b" }} tickFormatter={(v: string) => v.slice(5)} />
                  <YAxis tick={{ fontSize: 11, fill: "#64748b" }} allowDecimals={false} />
                  <Tooltip />
                  <Legend wrapperStyle={{ fontSize: "12px" }} />
                  <Line type="monotone" dataKey="created" stroke="#2563eb" strokeWidth={2} name="Created" />
                  <Line type="monotone" dataKey="resolved" stroke="#10b981" strokeWidth={2} name="Resolved" />
                  <Line type="monotone" dataKey="negative" stroke="#f43f5e" strokeWidth={2} name="Negative Sentiment" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h2 className="text-sm font-semibold text-slate-900 mb-1">Average Resolution Time by Category (hrs)</h2>
            <p className="text-xs text-slate-500 mb-4">Calculated from resolved tickets</p>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={catData} layout="vertical" margin={{ left: 10 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" horizontal={false} />
                  <XAxis type="number" tick={{ fontSize: 11, fill: "#64748b" }} />
                  <YAxis type="category" dataKey="name" width={125} tick={{ fontSize: 11, fill: "#334155" }} />
                  <Tooltip />
                  <Bar dataKey="avg_resolution_hours" name="Avg hours" radius={[0, 4, 4, 0]}>
                    {catData.map((_, i) => (
                      <Cell key={i} fill={COLORS[i % COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h2 className="text-sm font-semibold text-slate-900 mb-1">Negative Sentiment % by Category</h2>
            <p className="text-xs text-slate-500 mb-4">Identifies high-friction complaint areas</p>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={catData} layout="vertical" margin={{ left: 10 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" horizontal={false} />
                  <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11, fill: "#64748b" }} />
                  <YAxis type="category" dataKey="name" width={125} tick={{ fontSize: 11, fill: "#334155" }} />
                  <Tooltip />
                  <Bar dataKey="negative_pct" fill="#f43f5e" name="Negative %" radius={[0, 4, 4, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h2 className="text-sm font-semibold text-slate-900 mb-4">Priority Distribution</h2>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={priData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" vertical={false} />
                  <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#334155" }} />
                  <YAxis tick={{ fontSize: 11, fill: "#64748b" }} allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#2563eb" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <h2 className="text-sm font-semibold text-slate-900 mb-4">Sentiment Breakdown</h2>
            <div className="h-56">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={sentData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" vertical={false} />
                  <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#334155" }} />
                  <YAxis tick={{ fontSize: 11, fill: "#64748b" }} allowDecimals={false} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#10b981" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}

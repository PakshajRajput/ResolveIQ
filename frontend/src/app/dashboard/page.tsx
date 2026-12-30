"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  Clock,
  Inbox,
  SmilePlus,
  Sparkles,
  Ticket as TicketIcon,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { AppShell } from "@/components/layout/AppShell";
import { PriorityBadge, SentimentBadge, StatusBadge } from "@/components/ui/Badges";
import { ErrorState, LoadingState } from "@/components/ui/States";
import { apiRequest } from "@/lib/api";
import { formatDate } from "@/lib/utils";
import type { AnalyticsOverview, PaginatedTickets } from "@/types";

const SENTIMENT_COLORS: Record<string, string> = {
  Positive: "#10b981",
  Neutral: "#94a3b8",
  Negative: "#f43f5e",
};

const PRIORITY_COLORS: Record<string, string> = {
  Critical: "#dc2626",
  High: "#f97316",
  Medium: "#eab308",
  Low: "#64748b",
};

interface BreakdownItem {
  name: string;
  count: number;
}

interface TrendItem {
  date: string;
  created: number;
  resolved: number;
  negative: number;
}

interface AgentRow {
  agent_id: string | null;
  agent_name: string;
  assigned: number;
  open: number;
  resolved: number;
  critical: number;
}

export default function DashboardPage() {
  const [overview, setOverview] = useState<AnalyticsOverview | null>(null);
  const [categories, setCategories] = useState<BreakdownItem[]>([]);
  const [priorities, setPriorities] = useState<BreakdownItem[]>([]);
  const [sentiment, setSentiment] = useState<BreakdownItem[]>([]);
  const [trends, setTrends] = useState<TrendItem[]>([]);
  const [agents, setAgents] = useState<AgentRow[]>([]);
  const [recentTickets, setRecentTickets] = useState<PaginatedTickets | null>(null);
  const [criticalQueue, setCriticalQueue] = useState<PaginatedTickets | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ov, cat, pri, sent, tr, ag, rec, crit] = await Promise.all([
        apiRequest<AnalyticsOverview>("/analytics/overview"),
        apiRequest<BreakdownItem[]>("/analytics/categories"),
        apiRequest<BreakdownItem[]>("/analytics/priorities"),
        apiRequest<BreakdownItem[]>("/analytics/sentiment"),
        apiRequest<TrendItem[]>("/analytics/trends?days=30"),
        apiRequest<AgentRow[]>("/analytics/agents"),
        apiRequest<PaginatedTickets>("/tickets?page=1&page_size=6&sort_by=created_at&sort_order=desc"),
        apiRequest<PaginatedTickets>("/tickets?page=1&page_size=5&priority=Critical&sort_by=created_at&sort_order=desc"),
      ]);
      setOverview(ov);
      setCategories(cat);
      setPriorities(pri);
      setSentiment(sent);
      setTrends(tr);
      setAgents(ag);
      setRecentTickets(rec);
      setCriticalQueue(crit);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard data.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadData();
  }, [loadData]);

  return (
    <AppShell
      title="Overview Dashboard"
      subtitle="Live customer support metrics computed directly from database records"
      actions={
        <Link
          href="/triage"
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium transition-colors"
        >
          <Sparkles className="h-3.5 w-3.5" />
          AI Triage Playground
        </Link>
      }
    >
      {loading && <LoadingState label="Computing live support metrics..." />}
      {error && <ErrorState message={error} onRetry={loadData} />}

      {!loading && !error && overview && (
        <div className="space-y-6">
          {/* KPI Cards */}
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
            <KpiCard
              label="Total Tickets"
              value={overview.total_tickets}
              icon={<TicketIcon className="h-4 w-4 text-blue-600" />}
              iconBg="bg-blue-50"
            />
            <KpiCard
              label="Open Queue"
              value={overview.open_tickets}
              icon={<Inbox className="h-4 w-4 text-indigo-600" />}
              iconBg="bg-indigo-50"
            />
            <KpiCard
              label="Critical Open"
              value={overview.critical_tickets}
              icon={<AlertTriangle className="h-4 w-4 text-red-600" />}
              iconBg="bg-red-50"
              highlight={overview.critical_tickets > 0}
            />
            <KpiCard
              label="Avg Resolution"
              value={overview.avg_resolution_hours !== null ? `${overview.avg_resolution_hours}h` : "—"}
              icon={<Clock className="h-4 w-4 text-amber-600" />}
              iconBg="bg-amber-50"
            />
            <KpiCard
              label="Negative Sentiment"
              value={`${overview.negative_sentiment_pct}%`}
              icon={<SmilePlus className="h-4 w-4 text-rose-600" />}
              iconBg="bg-rose-50"
            />
          </div>

          {/* Trends & Sentiment Row */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200 p-5">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="text-sm font-semibold text-slate-900">
                    Ticket Volume Over Time (30 Days)
                  </h2>
                  <p className="text-xs text-slate-500">
                    Daily created vs. resolved support tickets
                  </p>
                </div>
              </div>
              <div className="h-64">
                <ResponsiveContainer width="100%" height="100%">
                  <LineChart data={trends}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis
                      dataKey="date"
                      tick={{ fontSize: 11, fill: "#64748b" }}
                      tickFormatter={(v: string) => v.slice(5)}
                    />
                    <YAxis tick={{ fontSize: 11, fill: "#64748b" }} allowDecimals={false} />
                    <Tooltip
                      contentStyle={{
                        borderRadius: "8px",
                        border: "1px solid #e2e8f0",
                        fontSize: "12px",
                      }}
                    />
                    <Line type="monotone" dataKey="created" stroke="#2563eb" strokeWidth={2} dot={false} name="Created" />
                    <Line type="monotone" dataKey="resolved" stroke="#10b981" strokeWidth={2} dot={false} name="Resolved" />
                    <Line type="monotone" dataKey="negative" stroke="#f43f5e" strokeWidth={1.5} strokeDasharray="4 4" dot={false} name="Negative" />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200 p-5">
              <h2 className="text-sm font-semibold text-slate-900">Sentiment Distribution</h2>
              <p className="text-xs text-slate-500 mb-3">VADER tone classification</p>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={sentiment}
                      dataKey="count"
                      nameKey="name"
                      cx="50%"
                      cy="50%"
                      innerRadius={52}
                      outerRadius={80}
                      paddingAngle={3}
                    >
                      {sentiment.map((entry) => (
                        <Cell key={entry.name} fill={SENTIMENT_COLORS[entry.name] || "#94a3b8"} />
                      ))}
                    </Pie>
                    <Tooltip />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="flex items-center justify-center gap-4 text-xs mt-1">
                {sentiment.map((s) => (
                  <div key={s.name} className="flex items-center gap-1.5">
                    <span
                      className="h-2.5 w-2.5 rounded-full"
                      style={{ backgroundColor: SENTIMENT_COLORS[s.name] || "#94a3b8" }}
                    />
                    <span className="text-slate-600">{s.name}:</span>
                    <span className="font-semibold text-slate-900">{s.count}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Categories, Priorities & Agent Workload */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
            <div className="bg-white rounded-xl border border-slate-200 p-5">
              <h2 className="text-sm font-semibold text-slate-900">Tickets by Category</h2>
              <p className="text-xs text-slate-500 mb-4">Top issue categories</p>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={categories} layout="vertical" margin={{ left: 10 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" horizontal={false} />
                    <XAxis type="number" tick={{ fontSize: 11, fill: "#64748b" }} allowDecimals={false} />
                    <YAxis
                      type="category"
                      dataKey="name"
                      width={120}
                      tick={{ fontSize: 11, fill: "#334155" }}
                    />
                    <Tooltip />
                    <Bar dataKey="count" fill="#2563eb" radius={[0, 4, 4, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200 p-5">
              <h2 className="text-sm font-semibold text-slate-900">Priority Distribution</h2>
              <p className="text-xs text-slate-500 mb-4">Tickets across urgency tiers</p>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={priorities}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" vertical={false} />
                    <XAxis dataKey="name" tick={{ fontSize: 11, fill: "#334155" }} />
                    <YAxis tick={{ fontSize: 11, fill: "#64748b" }} allowDecimals={false} />
                    <Tooltip />
                    <Bar dataKey="count" radius={[4, 4, 0, 0]}>
                      {priorities.map((entry) => (
                        <Cell key={entry.name} fill={PRIORITY_COLORS[entry.name] || "#64748b"} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200 p-5">
              <h2 className="text-sm font-semibold text-slate-900">Agent Workload</h2>
              <p className="text-xs text-slate-500 mb-4">Assigned, open, and resolved counts</p>
              <div className="space-y-3">
                {agents.map((ag) => (
                  <div
                    key={ag.agent_id || "unassigned"}
                    className="flex items-center justify-between p-2.5 rounded-lg bg-slate-50 border border-slate-100"
                  >
                    <div className="min-w-0">
                      <div className="text-xs font-semibold text-slate-900 truncate">
                        {ag.agent_name}
                      </div>
                      <div className="text-[11px] text-slate-500">
                        {ag.open} open · {ag.resolved} resolved
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      {ag.critical > 0 && (
                        <span className="px-1.5 py-0.5 rounded text-[10px] font-semibold bg-red-100 text-red-700">
                          {ag.critical} crit
                        </span>
                      )}
                      <span className="text-sm font-bold text-slate-800">{ag.assigned}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* High-Priority Queue & Recent Tickets */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
            <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
              <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
                <div>
                  <h2 className="text-sm font-semibold text-slate-900">Critical Priority Queue</h2>
                  <p className="text-xs text-slate-500">Immediate attention recommended</p>
                </div>
                <Link href="/tickets?priority=Critical" className="text-xs font-medium text-blue-600 hover:underline flex items-center gap-1">
                  View all <ArrowRight className="h-3 w-3" />
                </Link>
              </div>
              <div className="divide-y divide-slate-100">
                {criticalQueue?.items.length ? (
                  criticalQueue.items.map((t) => (
                    <Link
                      key={t.id}
                      href={`/tickets/${t.id}`}
                      className="flex items-center justify-between gap-3 px-5 py-3 hover:bg-slate-50 transition-colors"
                    >
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-mono text-slate-500">{t.ticket_number}</span>
                          <span className="text-sm font-medium text-slate-900 truncate">{t.subject}</span>
                        </div>
                        <div className="text-xs text-slate-500 mt-0.5">{t.category || "Uncategorized"}</div>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <SentimentBadge sentiment={t.sentiment} />
                        <StatusBadge status={t.status} />
                      </div>
                    </Link>
                  ))
                ) : (
                  <div className="px-5 py-8 text-center text-xs text-slate-500 flex flex-col items-center gap-1">
                    <CheckCircle2 className="h-5 w-5 text-emerald-500" />
                    No critical tickets in queue.
                  </div>
                )}
              </div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
              <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between">
                <div>
                  <h2 className="text-sm font-semibold text-slate-900">Recent Tickets</h2>
                  <p className="text-xs text-slate-500">Latest incoming support records</p>
                </div>
                <Link href="/tickets" className="text-xs font-medium text-blue-600 hover:underline flex items-center gap-1">
                  Open inbox <ArrowRight className="h-3 w-3" />
                </Link>
              </div>
              <div className="divide-y divide-slate-100">
                {recentTickets?.items.map((t) => (
                  <Link
                    key={t.id}
                    href={`/tickets/${t.id}`}
                    className="flex items-center justify-between gap-3 px-5 py-3 hover:bg-slate-50 transition-colors"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-mono text-slate-500">{t.ticket_number}</span>
                        <span className="text-sm font-medium text-slate-900 truncate">{t.subject}</span>
                      </div>
                      <div className="text-xs text-slate-500 mt-0.5">
                        {formatDate(t.created_at)} · {t.assigned_agent_name || "Unassigned"}
                      </div>
                    </div>
                    <div className="flex items-center gap-2 shrink-0">
                      <PriorityBadge priority={t.priority} />
                    </div>
                  </Link>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}

function KpiCard({
  label,
  value,
  icon,
  iconBg,
  highlight,
}: {
  label: string;
  value: string | number;
  icon: React.ReactNode;
  iconBg: string;
  highlight?: boolean;
}) {
  return (
    <div
      className={`bg-white rounded-xl border p-4 ${
        highlight ? "border-red-200 ring-1 ring-red-100" : "border-slate-200"
      }`}
    >
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs font-medium text-slate-500">{label}</span>
        <div className={`p-1.5 rounded-lg ${iconBg}`}>{icon}</div>
      </div>
      <div className="text-2xl font-bold text-slate-900 tracking-tight">{value}</div>
    </div>
  );
}

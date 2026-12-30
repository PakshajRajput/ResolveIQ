"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import {
  ArrowLeft,
  CheckCircle2,
  Clock,
  Cpu,
  Edit3,
  MessageSquare,
  Send,
  Sparkles,
  UserCheck,
  AlertTriangle,
} from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useAuth } from "@/components/layout/AuthContext";
import { HighlightedText } from "@/components/ai/HighlightedText";
import {
  ConfidenceBandBadge,
  EntityBadge,
  PriorityBadge,
  SentimentBadge,
  StatusBadge,
} from "@/components/ui/Badges";
import { ErrorState, LoadingState } from "@/components/ui/States";
import { apiRequest } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";
import type { Category, SimilarTicket, TicketDetail, User } from "@/types";

const STATUSES = ["New", "Open", "In Progress", "Waiting for Customer", "Escalated", "Resolved", "Closed"];
const PRIORITIES = ["Low", "Medium", "High", "Critical"];

export default function TicketDetailPage() {
  const params = useParams();
  const ticketId = params?.id as string;
  const { user } = useAuth();

  const [ticket, setTicket] = useState<TicketDetail | null>(null);
  const [similar, setSimilar] = useState<SimilarTicket[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [agents, setAgents] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [commentBody, setCommentBody] = useState("");
  const [savingMsg, setSavingMsg] = useState<string | null>(null);
  const [showOverride, setShowOverride] = useState(false);
  const [overrideCategory, setOverrideCategory] = useState("");
  const [overridePriority, setOverridePriority] = useState("");
  const [overrideReason, setOverrideReason] = useState("");

  const canEdit = user && ["admin", "manager", "agent"].includes(user.role);

  const loadTicket = useCallback(async () => {
    if (!ticketId) return;
    setLoading(true);
    setError(null);
    try {
      const [t, cats, usrs] = await Promise.all([
        apiRequest<TicketDetail>(`/tickets/${ticketId}`),
        apiRequest<Category[]>("/categories"),
        apiRequest<User[]>("/users"),
      ]);
      setTicket(t);
      setCategories(cats);
      setAgents(usrs.filter((u) => ["agent", "manager", "admin"].includes(u.role)));
      setOverrideCategory(t.category || "");
      setOverridePriority(t.priority || "Medium");

      const simRes = await apiRequest<{ similar_tickets: SimilarTicket[] }>("/nlp/similar", {
        method: "POST",
        body: JSON.stringify({
          subject: t.subject,
          description: t.description,
          top_k: 5,
          exclude_ticket_id: t.id,
        }),
      });
      setSimilar(simRes.similar_tickets);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load ticket.");
    } finally {
      setLoading(false);
    }
  }, [ticketId]);

  useEffect(() => {
    loadTicket();
  }, [loadTicket]);

  const flash = (msg: string) => {
    setSavingMsg(msg);
    setTimeout(() => setSavingMsg(null), 3000);
  };

  const handleStatusChange = async (newStatus: string) => {
    if (!ticket) return;
    try {
      const updated = await apiRequest<TicketDetail>(`/tickets/${ticket.id}/status`, {
        method: "POST",
        body: JSON.stringify({ status: newStatus }),
      });
      setTicket(updated);
      flash(`Status updated to ${newStatus}`);
    } catch (err) {
      flash(err instanceof Error ? err.message : "Failed to update status.");
    }
  };

  const handleAssign = async (agentId: string) => {
    if (!ticket) return;
    try {
      const updated = await apiRequest<TicketDetail>(`/tickets/${ticket.id}/assign`, {
        method: "POST",
        body: JSON.stringify({ agent_id: agentId || null }),
      });
      setTicket(updated);
      flash("Assignment updated");
    } catch (err) {
      flash(err instanceof Error ? err.message : "Failed to assign ticket.");
    }
  };

  const handleAddComment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ticket || !commentBody.trim()) return;
    try {
      await apiRequest(`/tickets/${ticket.id}/comments`, {
        method: "POST",
        body: JSON.stringify({ body: commentBody.trim(), is_internal: true }),
      });
      setCommentBody("");
      loadTicket();
      flash("Internal note added");
    } catch (err) {
      flash(err instanceof Error ? err.message : "Failed to add note.");
    }
  };

  const handleAcceptAI = async () => {
    if (!ticket?.latest_prediction) return;
    try {
      await apiRequest("/models/feedback", {
        method: "POST",
        body: JSON.stringify({
          ticket_id: ticket.id,
          prediction_id: ticket.latest_prediction.id,
          accepted: true,
          reason: "Agent verified AI prediction as accurate.",
        }),
      });
      loadTicket();
      flash("AI prediction accepted and recorded for model evaluation.");
    } catch (err) {
      flash(err instanceof Error ? err.message : "Failed to submit feedback.");
    }
  };

  const handleOverrideAI = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!ticket) return;
    try {
      await apiRequest("/models/feedback", {
        method: "POST",
        body: JSON.stringify({
          ticket_id: ticket.id,
          prediction_id: ticket.latest_prediction?.id,
          corrected_category: overrideCategory,
          corrected_priority: overridePriority,
          reason: overrideReason || "Manual review override",
          accepted: false,
        }),
      });
      setShowOverride(false);
      setOverrideReason("");
      loadTicket();
      flash("Override saved. Original AI prediction preserved for audit.");
    } catch (err) {
      flash(err instanceof Error ? err.message : "Failed to save override.");
    }
  };

  const pred = ticket?.latest_prediction;

  return (
    <AppShell
      title={ticket ? `${ticket.ticket_number} · ${ticket.subject}` : "Ticket Detail"}
      subtitle={ticket ? `Created ${formatDateTime(ticket.created_at)} · Channel: ${ticket.channel || "Web"}` : ""}
      actions={
        <Link
          href="/tickets"
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-xs font-medium text-slate-700"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Inbox
        </Link>
      }
    >
      {loading && <LoadingState label="Loading ticket & AI analysis..." />}
      {error && <ErrorState message={error} onRetry={loadTicket} />}

      {savingMsg && (
        <div className="mb-4 px-4 py-2.5 rounded-lg bg-emerald-50 border border-emerald-200 text-xs font-medium text-emerald-800">
          {savingMsg}
        </div>
      )}

      {!loading && !error && ticket && (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* LEFT: Ticket Complaint, Comments, History */}
          <div className="lg:col-span-7 space-y-5">
            <div className="bg-white rounded-xl border border-slate-200 p-6">
              <div className="flex flex-wrap items-center gap-2 mb-4">
                <StatusBadge status={ticket.status} />
                <PriorityBadge priority={ticket.priority} />
                <SentimentBadge sentiment={ticket.sentiment} />
                {ticket.category && (
                  <span className="px-2 py-0.5 rounded-md text-xs font-medium bg-slate-100 text-slate-700 border border-slate-200">
                    {ticket.category}
                  </span>
                )}
              </div>

              <h2 className="text-lg font-semibold text-slate-900 mb-3">
                {ticket.subject}
              </h2>

              <div className="p-4 rounded-lg bg-slate-50 border border-slate-200">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-2">
                  Customer Complaint (with NER Entity Highlights)
                </div>
                <HighlightedText text={ticket.description} entities={pred?.entities} />
              </div>

              <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 mt-4 pt-4 border-t border-slate-100 text-xs">
                <div>
                  <div className="text-slate-400">Customer</div>
                  <div className="font-medium text-slate-800">{ticket.customer_name || "—"}</div>
                </div>
                <div>
                  <div className="text-slate-400">Customer Email</div>
                  <div className="font-medium text-slate-800 truncate">{ticket.customer_email || "—"}</div>
                </div>
                <div>
                  <div className="text-slate-400">Recommended Dept</div>
                  <div className="font-medium text-slate-800">{ticket.recommended_department || "—"}</div>
                </div>
              </div>

              {ticket.resolution_summary && (
                <div className="mt-4 p-3.5 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-900">
                  <div className="font-semibold mb-0.5">Resolution Summary</div>
                  {ticket.resolution_summary}
                </div>
              )}
            </div>

            {/* Internal Comments */}
            <div className="bg-white rounded-xl border border-slate-200 p-6">
              <div className="flex items-center gap-2 mb-4">
                <MessageSquare className="h-4 w-4 text-slate-500" />
                <h3 className="text-sm font-semibold text-slate-900">
                  Internal Agent Notes ({ticket.comments.length})
                </h3>
              </div>

              <div className="space-y-3 mb-4">
                {ticket.comments.length === 0 ? (
                  <p className="text-xs text-slate-500">No internal notes yet.</p>
                ) : (
                  ticket.comments.map((c) => (
                    <div key={c.id} className="p-3 rounded-lg bg-slate-50 border border-slate-200">
                      <div className="flex items-center justify-between text-xs mb-1">
                        <span className="font-semibold text-slate-800">{c.author_name}</span>
                        <span className="text-slate-400">{formatDateTime(c.created_at)}</span>
                      </div>
                      <p className="text-sm text-slate-700 whitespace-pre-wrap">{c.body}</p>
                    </div>
                  ))
                )}
              </div>

              {canEdit && (
                <form onSubmit={handleAddComment} className="flex gap-2">
                  <input
                    value={commentBody}
                    onChange={(e) => setCommentBody(e.target.value)}
                    placeholder="Add an internal note for your team..."
                    className="flex-1 px-3 py-2 text-sm rounded-lg border border-slate-300 focus:outline-none focus:ring-2 focus:ring-blue-500"
                  />
                  <button
                    type="submit"
                    className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-xs font-medium"
                  >
                    <Send className="h-3.5 w-3.5" />
                    Post
                  </button>
                </form>
              )}
            </div>

            {/* Ticket History */}
            <div className="bg-white rounded-xl border border-slate-200 p-6">
              <div className="flex items-center gap-2 mb-4">
                <Clock className="h-4 w-4 text-slate-500" />
                <h3 className="text-sm font-semibold text-slate-900">Activity & Audit History</h3>
              </div>
              <div className="space-y-3">
                {ticket.events.map((ev) => (
                  <div key={ev.id} className="flex items-start gap-3 text-xs">
                    <span className="h-2 w-2 rounded-full bg-blue-500 mt-1.5 shrink-0" />
                    <div className="flex-1 min-w-0">
                      <span className="font-semibold text-slate-800">{ev.actor_name}</span>{" "}
                      <span className="text-slate-600">
                        {ev.event_type.replace(/_/g, " ")}
                        {ev.old_value ? ` from "${ev.old_value}"` : ""}
                        {ev.new_value ? ` to "${ev.new_value}"` : ""}
                      </span>
                      <div className="text-[11px] text-slate-400">{formatDateTime(ev.created_at)}</div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* RIGHT: AI Intelligence Panel & Actions */}
          <div className="lg:col-span-5 space-y-5">
            {/* Assignment & Status Actions */}
            {canEdit && (
              <div className="bg-white rounded-xl border border-slate-200 p-5 space-y-3">
                <div className="flex items-center gap-2 text-sm font-semibold text-slate-900">
                  <UserCheck className="h-4 w-4 text-blue-600" />
                  Workflow Actions
                </div>
                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-medium text-slate-500 mb-1">Status</label>
                    <select
                      value={ticket.status}
                      onChange={(e) => handleStatusChange(e.target.value)}
                      className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
                    >
                      {STATUSES.map((s) => (
                        <option key={s} value={s}>{s}</option>
                      ))}
                    </select>
                  </div>
                  <div>
                    <label className="block text-[11px] font-medium text-slate-500 mb-1">Assigned Agent</label>
                    <select
                      value={ticket.assigned_agent_id || ""}
                      onChange={(e) => handleAssign(e.target.value)}
                      className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-300 bg-white"
                    >
                      <option value="">Unassigned</option>
                      {agents.map((a) => (
                        <option key={a.id} value={a.id}>{a.full_name}</option>
                      ))}
                    </select>
                  </div>
                </div>
              </div>
            )}

            {/* AI Prediction Panel */}
            <div className="bg-white rounded-xl border border-blue-200 shadow-sm overflow-hidden">
              <div className="bg-blue-50/70 px-5 py-3.5 border-b border-blue-100 flex items-center justify-between">
                <div className="flex items-center gap-2 text-sm font-semibold text-blue-950">
                  <Sparkles className="h-4 w-4 text-blue-600" />
                  AI Triage Intelligence
                </div>
                {pred && (
                  <span className="text-[11px] font-mono text-blue-700 bg-white px-2 py-0.5 rounded border border-blue-200">
                    {pred.model_version}
                  </span>
                )}
              </div>

              {!pred ? (
                <div className="p-5 text-xs text-slate-500">No AI prediction recorded for this ticket yet.</div>
              ) : (
                <div className="p-5 space-y-4">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="text-[11px] text-slate-500">Predicted Category</div>
                      <div className="text-sm font-semibold text-slate-900 mt-0.5">
                        {pred.predicted_category}
                      </div>
                    </div>
                    <ConfidenceBandBadge band={pred.confidence_band} score={pred.category_confidence} />
                  </div>

                  {pred.confidence_band === "low" && (
                    <div className="flex items-center gap-2 p-2.5 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700">
                      <AlertTriangle className="h-4 w-4 shrink-0" />
                      Low confidence — mandatory human review recommended.
                    </div>
                  )}

                  <div className="grid grid-cols-2 gap-3 pt-2 border-t border-slate-100">
                    <div>
                      <div className="text-[11px] text-slate-500 mb-1">Predicted Priority</div>
                      <div className="flex items-center gap-2">
                        <PriorityBadge priority={pred.predicted_priority} />
                        <span className="text-xs text-slate-500">
                          {Math.round(pred.priority_confidence * 100)}%
                        </span>
                      </div>
                    </div>
                    <div>
                      <div className="text-[11px] text-slate-500 mb-1">Sentiment Score</div>
                      <div className="flex items-center gap-2">
                        <SentimentBadge sentiment={pred.sentiment_label} />
                        <span className="text-xs font-mono text-slate-600">
                          {pred.sentiment_compound.toFixed(2)}
                        </span>
                      </div>
                    </div>
                  </div>

                  {/* Contributing Features */}
                  {pred.top_features && pred.top_features.length > 0 && (
                    <div className="pt-3 border-t border-slate-100">
                      <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-2">
                        Top Contributing Features
                      </div>
                      <div className="space-y-1.5">
                        {pred.top_features.slice(0, 5).map((f) => (
                          <div key={f.feature} className="flex items-center justify-between text-xs">
                            <span className="font-mono text-slate-700">{f.feature}</span>
                            <span
                              className={`font-mono font-medium ${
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

                  {/* Keywords */}
                  {pred.keywords && pred.keywords.length > 0 && (
                    <div className="pt-3 border-t border-slate-100">
                      <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-2">
                        Extracted Keywords
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {pred.keywords.map((kw) => (
                          <span
                            key={kw}
                            className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 text-xs font-medium"
                          >
                            {kw}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Entities */}
                  {pred.entities && pred.entities.length > 0 && (
                    <div className="pt-3 border-t border-slate-100">
                      <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-2">
                        Named Entities ({pred.entities.length})
                      </div>
                      <div className="space-y-1.5">
                        {pred.entities.map((ent, idx) => (
                          <div key={`${ent.label}-${idx}`} className="flex items-center justify-between text-xs">
                            <span className="text-slate-800 font-medium truncate">{ent.text}</span>
                            <EntityBadge label={ent.label} />
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Human Review Buttons */}
                  {canEdit && (
                    <div className="pt-3 border-t border-slate-100 space-y-2.5">
                      {!showOverride ? (
                        <div className="flex gap-2">
                          <button
                            onClick={handleAcceptAI}
                            className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium"
                          >
                            <CheckCircle2 className="h-3.5 w-3.5" />
                            Accept AI
                          </button>
                          <button
                            onClick={() => setShowOverride(true)}
                            className="flex-1 inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 bg-white hover:bg-slate-50 text-slate-700 text-xs font-medium"
                          >
                            <Edit3 className="h-3.5 w-3.5" />
                            Override
                          </button>
                        </div>
                      ) : (
                        <form onSubmit={handleOverrideAI} className="space-y-2.5 p-3 rounded-lg bg-slate-50 border border-slate-200">
                          <div className="text-xs font-semibold text-slate-800">Human Review Override</div>
                          <select
                            value={overrideCategory}
                            onChange={(e) => setOverrideCategory(e.target.value)}
                            className="w-full px-2.5 py-1.5 text-xs rounded border border-slate-300 bg-white"
                          >
                            {categories.map((c) => (
                              <option key={c.id} value={c.name}>{c.name}</option>
                            ))}
                          </select>
                          <select
                            value={overridePriority}
                            onChange={(e) => setOverridePriority(e.target.value)}
                            className="w-full px-2.5 py-1.5 text-xs rounded border border-slate-300 bg-white"
                          >
                            {PRIORITIES.map((p) => (
                              <option key={p} value={p}>{p}</option>
                            ))}
                          </select>
                          <input
                            value={overrideReason}
                            onChange={(e) => setOverrideReason(e.target.value)}
                            placeholder="Reason for correction (optional)"
                            className="w-full px-2.5 py-1.5 text-xs rounded border border-slate-300 bg-white"
                          />
                          <div className="flex gap-2">
                            <button
                              type="submit"
                              className="flex-1 py-1.5 rounded bg-blue-600 text-white text-xs font-medium hover:bg-blue-700"
                            >
                              Save Correction
                            </button>
                            <button
                              type="button"
                              onClick={() => setShowOverride(false)}
                              className="px-3 py-1.5 rounded border border-slate-300 bg-white text-xs text-slate-600"
                            >
                              Cancel
                            </button>
                          </div>
                        </form>
                      )}
                      {ticket.feedback_count > 0 && (
                        <div className="text-[11px] text-slate-500 text-center">
                          {ticket.feedback_count} human review record(s) logged.
                        </div>
                      )}
                    </div>
                  )}
                </div>
              )}
            </div>

            {/* Similar Historical Tickets */}
            <div className="bg-white rounded-xl border border-slate-200 p-5">
              <div className="flex items-center gap-2 mb-3">
                <Cpu className="h-4 w-4 text-slate-500" />
                <h3 className="text-sm font-semibold text-slate-900">
                  Similar Historical Tickets
                </h3>
              </div>
              {similar.length === 0 ? (
                <p className="text-xs text-slate-500">No closely matching historical tickets found.</p>
              ) : (
                <div className="space-y-3">
                  {similar.map((s) => (
                    <Link
                      key={s.id}
                      href={`/tickets/${s.id}`}
                      className="block p-3 rounded-lg border border-slate-200 hover:border-blue-300 hover:bg-blue-50/30 transition-colors"
                    >
                      <div className="flex items-center justify-between gap-2 mb-1">
                        <span className="font-mono text-xs text-slate-500">{s.ticket_number}</span>
                        <span className="px-2 py-0.5 rounded-full bg-blue-50 text-blue-700 text-[11px] font-semibold">
                          {s.similarity_percent}% match
                        </span>
                      </div>
                      <div className="text-xs font-semibold text-slate-900 line-clamp-1">{s.subject}</div>
                      <div className="flex items-center gap-2 mt-1 text-[11px] text-slate-500">
                        <span>{s.category || "Uncategorized"}</span>
                        <span>·</span>
                        <span>{s.status}</span>
                      </div>
                      {s.resolution_summary && (
                        <p className="mt-1.5 text-[11px] text-slate-600 line-clamp-2 bg-slate-50 p-1.5 rounded">
                          {s.resolution_summary}
                        </p>
                      )}
                    </Link>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}

"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Plus, Save, Shield, Users } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useAuth } from "@/components/layout/AuthContext";
import { ErrorState, LoadingState } from "@/components/ui/States";
import { apiRequest } from "@/lib/api";
import type { Category, OrganizationSettings, User } from "@/types";

export default function SettingsPage() {
  const { user: currentUser } = useAuth();
  const [users, setUsers] = useState<User[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [org, setOrg] = useState<OrganizationSettings | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [hiThresh, setHiThresh] = useState("0.75");
  const [medThresh, setMedThresh] = useState("0.50");
  const [newCatName, setNewCatName] = useState("");
  const [newCatDept, setNewCatDept] = useState("");

  const isAdmin = currentUser?.role === "admin";

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [u, c, o] = await Promise.all([
        apiRequest<User[]>("/users"),
        apiRequest<Category[]>("/categories"),
        apiRequest<OrganizationSettings>("/settings"),
      ]);
      setUsers(u);
      setCategories(c);
      setOrg(o);
      setHiThresh(String(o.high_confidence_threshold));
      setMedThresh(String(o.medium_confidence_threshold));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load settings.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const flash = (msg: string) => {
    setNotice(msg);
    setTimeout(() => setNotice(null), 3000);
  };

  const saveThresholds = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await apiRequest("/settings", {
        method: "PATCH",
        body: JSON.stringify({
          high_confidence_threshold: parseFloat(hiThresh),
          medium_confidence_threshold: parseFloat(medThresh),
        }),
      });
      flash("Confidence thresholds updated successfully.");
      load();
    } catch (err) {
      flash(err instanceof Error ? err.message : "Failed to save thresholds.");
    }
  };

  const addCategory = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newCatName.trim()) return;
    try {
      await apiRequest("/categories", {
        method: "POST",
        body: JSON.stringify({
          name: newCatName.trim(),
          department: newCatDept.trim() || undefined,
          sla_hours: 24,
        }),
      });
      setNewCatName("");
      setNewCatDept("");
      flash("Category added.");
      load();
    } catch (err) {
      flash(err instanceof Error ? err.message : "Failed to add category.");
    }
  };

  const toggleUserActive = async (target: User) => {
    try {
      await apiRequest(`/users/${target.id}`, {
        method: "PATCH",
        body: JSON.stringify({ is_active: !target.is_active }),
      });
      flash(`${target.full_name} ${target.is_active ? "disabled" : "activated"}.`);
      load();
    } catch (err) {
      flash(err instanceof Error ? err.message : "Failed to update user.");
    }
  };

  return (
    <AppShell
      title="Settings & Users"
      subtitle="Organization configuration, RBAC user directory, ticket categories, and AI confidence bands"
    >
      {loading && <LoadingState label="Loading workspace settings..." />}
      {error && <ErrorState message={error} onRetry={load} />}

      {notice && (
        <div className="mb-4 px-4 py-2.5 rounded-lg bg-emerald-50 border border-emerald-200 text-xs font-medium text-emerald-800">
          {notice}
        </div>
      )}

      {!loading && !error && org && (
        <div className="space-y-6">
          {/* Confidence Thresholds */}
          <div className="bg-white rounded-xl border border-slate-200 p-6">
            <div className="flex items-center gap-2 mb-3">
              <Shield className="h-4 w-4 text-blue-600" />
              <h2 className="text-sm font-semibold text-slate-900">
                AI Confidence Bands & Organization Settings
              </h2>
            </div>
            <p className="text-xs text-slate-500 mb-4">
              Organization: <strong className="text-slate-800">{org.name}</strong>. Configure thresholds that control when AI triage recommendations require manual review.
            </p>
            <form onSubmit={saveThresholds} className="grid grid-cols-1 sm:grid-cols-3 gap-4 items-end max-w-2xl">
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  High Confidence Threshold
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0.5"
                  max="0.99"
                  value={hiThresh}
                  disabled={!isAdmin}
                  onChange={(e) => setHiThresh(e.target.value)}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 disabled:bg-slate-50"
                />
              </div>
              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  Medium Confidence Threshold
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0.2"
                  max="0.95"
                  value={medThresh}
                  disabled={!isAdmin}
                  onChange={(e) => setMedThresh(e.target.value)}
                  className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 disabled:bg-slate-50"
                />
              </div>
              {isAdmin && (
                <button
                  type="submit"
                  className="inline-flex items-center justify-center gap-1.5 px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 text-white text-xs font-medium"
                >
                  <Save className="h-3.5 w-3.5" /> Save Thresholds
                </button>
              )}
            </form>
          </div>

          {/* Categories */}
          <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
            <h2 className="text-sm font-semibold text-slate-900">Ticket Categories & SLA Hours</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {categories.map((c) => (
                <div key={c.id} className="p-3 rounded-lg border border-slate-200 bg-slate-50/50">
                  <div className="flex items-center gap-2">
                    <span className="h-2.5 w-2.5 rounded-full" style={{ backgroundColor: c.color }} />
                    <span className="text-sm font-semibold text-slate-900">{c.name}</span>
                  </div>
                  <div className="text-xs text-slate-500 mt-1">
                    {c.department || "General"} · SLA: {c.sla_hours}h
                  </div>
                </div>
              ))}
            </div>
            {(isAdmin || currentUser?.role === "manager") && (
              <form onSubmit={addCategory} className="flex flex-wrap gap-2 pt-2">
                <input
                  value={newCatName}
                  onChange={(e) => setNewCatName(e.target.value)}
                  placeholder="New category name"
                  className="px-3 py-1.5 text-xs rounded-lg border border-slate-300"
                />
                <input
                  value={newCatDept}
                  onChange={(e) => setNewCatDept(e.target.value)}
                  placeholder="Department (optional)"
                  className="px-3 py-1.5 text-xs rounded-lg border border-slate-300"
                />
                <button
                  type="submit"
                  className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-slate-900 text-white text-xs font-medium hover:bg-slate-800"
                >
                  <Plus className="h-3.5 w-3.5" /> Add Category
                </button>
              </form>
            )}
          </div>

          {/* Users Table */}
          <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
            <div className="px-5 py-4 border-b border-slate-200 flex items-center gap-2">
              <Users className="h-4 w-4 text-slate-500" />
              <h2 className="text-sm font-semibold text-slate-900">Organization Users ({users.length})</h2>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-sm">
                <thead className="bg-slate-50 border-b border-slate-200 text-xs text-slate-500 uppercase">
                  <tr>
                    <th className="py-3 px-4">Name</th>
                    <th className="py-3 px-4">Email</th>
                    <th className="py-3 px-4">Role</th>
                    <th className="py-3 px-4">Department</th>
                    <th className="py-3 px-4">Status</th>
                    {isAdmin && <th className="py-3 px-4">Action</th>}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {users.map((u) => (
                    <tr key={u.id}>
                      <td className="py-3 px-4 font-medium text-slate-900">{u.full_name}</td>
                      <td className="py-3 px-4 text-xs text-slate-600">{u.email}</td>
                      <td className="py-3 px-4 capitalize text-xs font-semibold text-blue-700">{u.role}</td>
                      <td className="py-3 px-4 text-xs text-slate-600">{u.department || "—"}</td>
                      <td className="py-3 px-4">
                        <span
                          className={`px-2 py-0.5 rounded-full text-xs font-medium ${
                            u.is_active ? "bg-emerald-50 text-emerald-700" : "bg-slate-100 text-slate-500"
                          }`}
                        >
                          {u.is_active ? "Active" : "Disabled"}
                        </span>
                      </td>
                      {isAdmin && (
                        <td className="py-3 px-4">
                          {u.id !== currentUser?.id && (
                            <button
                              onClick={() => toggleUserActive(u)}
                              className="text-xs font-medium text-blue-600 hover:underline"
                            >
                              {u.is_active ? "Disable" : "Activate"}
                            </button>
                          )}
                        </td>
                      )}
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}

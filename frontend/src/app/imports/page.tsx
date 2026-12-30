"use client";

import React, { useCallback, useEffect, useState } from "react";
import { AlertCircle, CheckCircle2, FileSpreadsheet, UploadCloud } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { useAuth } from "@/components/layout/AuthContext";
import { ErrorState, LoadingState } from "@/components/ui/States";
import { apiRequest } from "@/lib/api";
import { formatDateTime } from "@/lib/utils";
import type { ImportErrorItem, ImportRecord } from "@/types";

export default function ImportsPage() {
  const { user } = useAuth();
  const [imports, setImports] = useState<ImportRecord[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [file, setFile] = useState<File | null>(null);
  const [previewHeaders, setPreviewHeaders] = useState<string[]>([]);
  const [previewRows, setPreviewRows] = useState<string[][]>([]);
  const [runPredictions, setRunPredictions] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [result, setResult] = useState<ImportRecord | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);

  const [selectedImportErrors, setSelectedImportErrors] = useState<ImportErrorItem[] | null>(null);
  const [selectedImportName, setSelectedImportName] = useState<string>("");

  const canUpload = user && ["admin", "manager"].includes(user.role);

  const loadImports = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const rows = await apiRequest<ImportRecord[]>("/imports");
      setImports(rows);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load import history.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadImports();
  }, [loadImports]);

  const handleFileChange = async (f: File | null) => {
    setFile(f);
    setResult(null);
    setUploadError(null);
    setPreviewHeaders([]);
    setPreviewRows([]);
    if (!f) return;

    const text = await f.text();
    const lines = text.split(/\r?\n/).filter((l) => l.trim()).slice(0, 6);
    if (lines.length > 0) {
      setPreviewHeaders(lines[0].split(",").map((h) => h.replace(/^"|"$/g, "").trim()));
      setPreviewRows(
        lines.slice(1).map((line) => line.split(",").map((cell) => cell.replace(/^"|"$/g, "").trim()))
      );
    }
  };

  const handleUpload = async () => {
    if (!file) return;
    setUploading(true);
    setUploadError(null);
    setResult(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      fd.append("run_predictions", String(runPredictions));
      const res = await apiRequest<ImportRecord>("/imports", {
        method: "POST",
        body: fd,
      });
      setResult(res);
      setFile(null);
      setPreviewHeaders([]);
      setPreviewRows([]);
      loadImports();
    } catch (err) {
      setUploadError(err instanceof Error ? err.message : "CSV upload failed.");
    } finally {
      setUploading(false);
    }
  };

  const viewErrors = async (imp: ImportRecord) => {
    try {
      const errs = await apiRequest<ImportErrorItem[]>(`/imports/${imp.id}/errors`);
      setSelectedImportName(imp.filename);
      setSelectedImportErrors(errs);
    } catch {
      setSelectedImportErrors([]);
    }
  };

  return (
    <AppShell
      title="Dataset Management"
      subtitle="Upload CSV customer support datasets with validation, deduplication, PII masking, and automatic NLP triage"
    >
      <div className="space-y-6">
        {canUpload ? (
          <div className="bg-white rounded-xl border border-slate-200 p-6 space-y-4">
            <div className="flex items-start justify-between gap-4">
              <div>
                <h2 className="text-sm font-semibold text-slate-900">Upload Customer Support CSV</h2>
                <p className="text-xs text-slate-500 mt-0.5">
                  Expected columns: <code className="bg-slate-100 px-1 rounded">subject</code>,{" "}
                  <code className="bg-slate-100 px-1 rounded">description</code> (required), plus optional{" "}
                  <code className="bg-slate-100 px-1 rounded">category</code>,{" "}
                  <code className="bg-slate-100 px-1 rounded">priority</code>,{" "}
                  <code className="bg-slate-100 px-1 rounded">customer_name</code>,{" "}
                  <code className="bg-slate-100 px-1 rounded">customer_email</code>.
                </p>
              </div>
            </div>

            <label className="flex flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-300 bg-slate-50/70 hover:bg-blue-50/30 hover:border-blue-400 transition-colors p-8 cursor-pointer">
              <UploadCloud className="h-8 w-8 text-blue-600 mb-2" />
              <span className="text-sm font-medium text-slate-800">
                {file ? file.name : "Click to select a CSV file"}
              </span>
              <span className="text-xs text-slate-500 mt-1">
                Max 10 MB · UTF-8 CSV format
              </span>
              <input
                type="file"
                accept=".csv,text/csv"
                className="hidden"
                onChange={(e) => handleFileChange(e.target.files?.[0] || null)}
              />
            </label>

            {previewHeaders.length > 0 && (
              <div className="space-y-3">
                <div className="text-xs font-semibold text-slate-700">
                  Preview (first {previewRows.length} rows)
                </div>
                <div className="overflow-x-auto border border-slate-200 rounded-lg">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 border-b border-slate-200">
                      <tr>
                        {previewHeaders.slice(0, 6).map((h) => (
                          <th key={h} className="py-2 px-3 font-semibold text-slate-600">{h}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100">
                      {previewRows.map((row, idx) => (
                        <tr key={idx}>
                          {row.slice(0, 6).map((cell, ci) => (
                            <td key={ci} className="py-2 px-3 text-slate-700 max-w-[200px] truncate">{cell}</td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="flex flex-wrap items-center justify-between gap-3 pt-2">
                  <label className="inline-flex items-center gap-2 text-xs text-slate-700 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={runPredictions}
                      onChange={(e) => setRunPredictions(e.target.checked)}
                      className="rounded border-slate-300 text-blue-600"
                    />
                    Automatically run AI triage predictions on imported rows
                  </label>
                  <button
                    onClick={handleUpload}
                    disabled={uploading}
                    className="px-4 py-2 rounded-lg bg-blue-600 hover:bg-blue-700 disabled:opacity-60 text-white text-xs font-medium transition-colors"
                  >
                    {uploading ? "Validating & Importing..." : "Validate & Import CSV"}
                  </button>
                </div>
              </div>
            )}

            {uploadError && (
              <div className="flex items-start gap-2 p-3 rounded-lg bg-red-50 border border-red-200 text-xs text-red-700">
                <AlertCircle className="h-4 w-4 shrink-0 mt-0.5" />
                {uploadError}
              </div>
            )}

            {result && (
              <div className="p-4 rounded-lg bg-emerald-50 border border-emerald-200 space-y-2">
                <div className="flex items-center gap-2 text-sm font-semibold text-emerald-900">
                  <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                  Import complete: {result.filename}
                </div>
                <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-2 text-xs">
                  <Stat label="Total" value={result.total_records} />
                  <Stat label="Imported" value={result.imported_records} />
                  <Stat label="Rejected" value={result.rejected_records} />
                  <Stat label="Duplicates" value={result.duplicate_records} />
                  <Stat label="Missing Labels" value={result.missing_labels} />
                  <Stat label="AI Predicted" value={result.predictions_generated} />
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="rounded-lg border border-amber-200 bg-amber-50 p-4 text-xs text-amber-800">
            CSV dataset uploads are restricted to Administrators and Support Managers. You can still view historical import reports below.
          </div>
        )}

        {/* Import History */}
        <div className="bg-white rounded-xl border border-slate-200 overflow-hidden">
          <div className="px-5 py-4 border-b border-slate-200 flex items-center gap-2">
            <FileSpreadsheet className="h-4 w-4 text-slate-500" />
            <h2 className="text-sm font-semibold text-slate-900">Import History</h2>
          </div>

          {loading && <LoadingState label="Loading import history..." />}
          {error && <ErrorState message={error} onRetry={loadImports} />}

          {!loading && !error && imports.length === 0 && (
            <div className="p-8 text-center text-xs text-slate-500">
              No CSV imports recorded yet. Upload a dataset above to see its data quality report here.
            </div>
          )}

          {!loading && !error && imports.length > 0 && (
            <div className="overflow-x-auto">
              <table className="w-full text-left border-collapse text-xs">
                <thead className="bg-slate-50 border-b border-slate-200 uppercase text-[10px] tracking-wider text-slate-500">
                  <tr>
                    <th className="py-3 px-4">File</th>
                    <th className="py-3 px-4">Uploaded By</th>
                    <th className="py-3 px-4">Status</th>
                    <th className="py-3 px-4">Total</th>
                    <th className="py-3 px-4">Imported</th>
                    <th className="py-3 px-4">Rejected</th>
                    <th className="py-3 px-4">Duplicates</th>
                    <th className="py-3 px-4">AI Preds</th>
                    <th className="py-3 px-4">Date</th>
                    <th className="py-3 px-4">Errors</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {imports.map((imp) => (
                    <tr key={imp.id} className="hover:bg-slate-50">
                      <td className="py-3 px-4 font-medium text-slate-900">{imp.filename}</td>
                      <td className="py-3 px-4 text-slate-600">{imp.uploaded_by_name}</td>
                      <td className="py-3 px-4 capitalize">
                        <span
                          className={`px-2 py-0.5 rounded-full text-[11px] font-medium ${
                            imp.status === "completed"
                              ? "bg-emerald-50 text-emerald-700"
                              : imp.status === "partial"
                              ? "bg-amber-50 text-amber-700"
                              : "bg-red-50 text-red-700"
                          }`}
                        >
                          {imp.status}
                        </span>
                      </td>
                      <td className="py-3 px-4">{imp.total_records}</td>
                      <td className="py-3 px-4 text-emerald-700 font-semibold">{imp.imported_records}</td>
                      <td className="py-3 px-4 text-rose-600">{imp.rejected_records}</td>
                      <td className="py-3 px-4">{imp.duplicate_records}</td>
                      <td className="py-3 px-4 text-blue-600 font-medium">{imp.predictions_generated}</td>
                      <td className="py-3 px-4 text-slate-500 whitespace-nowrap">{formatDateTime(imp.created_at)}</td>
                      <td className="py-3 px-4">
                        {imp.rejected_records > 0 ? (
                          <button
                            onClick={() => viewErrors(imp)}
                            className="text-blue-600 hover:underline font-medium"
                          >
                            View ({imp.rejected_records})
                          </button>
                        ) : (
                          <span className="text-slate-400">None</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {selectedImportErrors && (
          <div className="bg-white rounded-xl border border-slate-200 p-5">
            <div className="flex items-center justify-between mb-3">
              <h3 className="text-sm font-semibold text-slate-900">
                Rejected Rows — {selectedImportName}
              </h3>
              <button
                onClick={() => setSelectedImportErrors(null)}
                className="text-xs text-slate-500 hover:text-slate-800"
              >
                Close
              </button>
            </div>
            <div className="space-y-2 max-h-64 overflow-y-auto">
              {selectedImportErrors.map((er) => (
                <div key={er.id} className="p-2.5 rounded-lg bg-red-50/70 border border-red-100 text-xs">
                  <span className="font-mono font-semibold text-red-700">Row {er.row_number}:</span>{" "}
                  <span className="text-slate-700">{er.reason}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}

function Stat({ label, value }: { label: string; value: number }) {
  return (
    <div className="bg-white rounded-md border border-emerald-200 px-2.5 py-1.5">
      <div className="text-[10px] text-emerald-700 uppercase">{label}</div>
      <div className="text-sm font-bold text-slate-900">{value}</div>
    </div>
  );
}

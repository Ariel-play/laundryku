"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Pagination } from "@/components/Pagination";
import { apiFetch, ApiError, API_BASE_URL } from "@/services/api";
import { formatDateTime } from "@/services/format";
import type {
  AuditLogDbItem,
  AuditLogSummary,
  Paginated,
  RetryLogEntry,
} from "@/services/types";

interface SimState {
  is_development: boolean;
  ai_simulate_failure: boolean;
  notifier_simulate_failure: boolean;
}

function AuditLogsContent() {
  const [summary, setSummary] = useState<AuditLogSummary | null>(null);
  const [dbLogs, setDbLogs] = useState<Paginated<AuditLogDbItem>>({
    items: [],
    total: 0,
    page: 1,
    page_size: 15,
    total_pages: 1,
  });
  const [retryLogs, setRetryLogs] = useState<RetryLogEntry[]>([]);
  const [sim, setSim] = useState<SimState | null>(null);
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const loadAll = useCallback(async () => {
    try {
      const qs = statusFilter ? `&status_code=${encodeURIComponent(statusFilter)}` : "";
      const [sumRes, dbRes, retryRes, simRes] = await Promise.all([
        apiFetch<AuditLogSummary>("/api/audit-logs/summary"),
        apiFetch<Paginated<AuditLogDbItem>>(`/api/audit-logs?page=${page}&page_size=15${qs}`),
        apiFetch<{ items: RetryLogEntry[] }>("/api/audit-logs/retry?limit=20"),
        apiFetch<SimState>("/api/admin/simulations"),
      ]);
      setSummary(sumRes);
      setDbLogs(dbRes);
      setRetryLogs(retryRes.items);
      setSim(simRes);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal memuat audit log.");
    }
  }, [page, statusFilter]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  async function triggerDemoStatus(path: string, label: string) {
    setMessage("");
    setError("");
    try {
      const res = await fetch(`${API_BASE_URL}${path}`, { credentials: "include" });
      setMessage(`Permintaan demo ${label} selesai dengan status HTTP ${res.status}.`);
      await loadAll();
    } catch {
      setError("Gagal menghubungi endpoint demo.");
    }
  }

  async function toggleSim(key: "ai_simulate_failure" | "notifier_simulate_failure") {
    if (!sim) return;
    setError("");
    try {
      const updated = await apiFetch<SimState>("/api/admin/simulations", {
        method: "PATCH",
        body: JSON.stringify({ [key]: !sim[key] }),
      });
      setSim(updated);
      setMessage("Pengaturan simulasi kegagalan berhasil diperbarui.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal mengubah simulasi.");
    }
  }

  return (
    <div className="space-y-6">
      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}
      {message && (
        <div className="rounded-xl border border-teal-200 bg-teal-50 px-4 py-3 text-sm text-teal-800">
          {message}
        </div>
      )}

      {summary && (
        <>
          <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            <div className="card p-4">
              <p className="text-xs font-semibold uppercase text-slate-500">Total Request</p>
              <p className="mt-1 text-2xl font-extrabold text-slate-900">
                {summary.total_requests}
              </p>
            </div>
            <div className="card p-4">
              <p className="text-xs font-semibold uppercase text-emerald-600">Status 200</p>
              <p className="mt-1 text-2xl font-extrabold text-emerald-700">
                {summary.frequency_by_status["200"] || 0}
              </p>
            </div>
            <div className="card p-4">
              <p className="text-xs font-semibold uppercase text-amber-600">Status 404</p>
              <p className="mt-1 text-2xl font-extrabold text-amber-700">
                {summary.frequency_by_status["404"] || 0}
              </p>
            </div>
            <div className="card p-4">
              <p className="text-xs font-semibold uppercase text-rose-600">Status 500</p>
              <p className="mt-1 text-2xl font-extrabold text-rose-700">
                {summary.frequency_by_status["500"] || 0}
              </p>
            </div>
            <div className="card p-4">
              <p className="text-xs font-semibold uppercase text-indigo-600">IP Unik</p>
              <p className="mt-1 text-2xl font-extrabold text-indigo-700">
                {summary.unique_ip_count}
              </p>
            </div>
          </section>

          <section className="grid gap-6 lg:grid-cols-2">
            <div className="card p-5">
              <h2 className="mb-3 font-bold text-slate-900">
                Endpoint per Kode Status (MemoryLogTracker)
              </h2>
              <div className="space-y-3 text-xs">
                {Object.entries(summary.endpoints_by_status).map(([code, paths]) => (
                  <div key={code} className="rounded-xl border border-slate-100 bg-slate-50 p-3">
                    <p className="font-bold text-slate-900">HTTP {code}</p>
                    <p className="mt-1 break-all font-mono text-slate-600">
                      {paths.length > 0 ? paths.join(", ") : "(belum ada)"}
                    </p>
                  </div>
                ))}
              </div>
            </div>

            <div className="card space-y-4 p-5">
              <h2 className="font-bold text-slate-900">
                Kontrol Demo (Mode Development / Admin)
              </h2>
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  onClick={() => triggerDemoStatus("/health", "200")}
                  className="btn-secondary text-xs"
                >
                  Uji Request 200
                </button>
                <button
                  type="button"
                  onClick={() => triggerDemoStatus("/api/demo-tidak-ada-404", "404")}
                  className="btn-secondary text-xs"
                >
                  Uji Request 404
                </button>
                <button
                  type="button"
                  onClick={() => triggerDemoStatus("/api/dev/trigger-500", "500")}
                  className="btn-danger text-xs"
                >
                  Uji Request 500
                </button>
              </div>
              {sim && (
                <div className="space-y-2 border-t border-slate-100 pt-3 text-sm">
                  <p className="text-xs text-slate-500">
                    Simulasi kegagalan sementara (memicu retry 1, 2, 4 dtk &amp; fallback lokal):
                  </p>
                  <label className="flex items-center justify-between rounded-xl bg-slate-50 px-3 py-2">
                    <span>Simulasi Kegagalan AI Evaluator</span>
                    <input
                      type="checkbox"
                      disabled={!sim.is_development}
                      checked={sim.ai_simulate_failure}
                      onChange={() => toggleSim("ai_simulate_failure")}
                    />
                  </label>
                  <label className="flex items-center justify-between rounded-xl bg-slate-50 px-3 py-2">
                    <span>Simulasi Kegagalan Notifikasi</span>
                    <input
                      type="checkbox"
                      disabled={!sim.is_development}
                      checked={sim.notifier_simulate_failure}
                      onChange={() => toggleSim("notifier_simulate_failure")}
                    />
                  </label>
                </div>
              )}
            </div>
          </section>
        </>
      )}

      <section className="card p-5">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-bold text-slate-900">Riwayat Aktivitas (PostgreSQL audit_logs)</h2>
          <select
            className="input-field w-44"
            value={statusFilter}
            onChange={(e) => {
              setStatusFilter(e.target.value);
              setPage(1);
            }}
          >
            <option value="">Semua Status</option>
            <option value="200">200 OK</option>
            <option value="201">201 Created</option>
            <option value="404">404 Not Found</option>
            <option value="422">422 Validation</option>
            <option value="500">500 Server Error</option>
          </select>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 uppercase text-slate-500">
                <th className="py-2 pr-3">Waktu</th>
                <th className="py-2 pr-3">IP</th>
                <th className="py-2 pr-3">Metode</th>
                <th className="py-2 pr-3">Endpoint (Disamarkan)</th>
                <th className="py-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {dbLogs.items.map((log) => (
                <tr key={log.id}>
                  <td className="py-2 pr-3 text-slate-500">{formatDateTime(log.created_at)}</td>
                  <td className="py-2 pr-3 font-mono">{log.ip_address}</td>
                  <td className="py-2 pr-3 font-semibold">{log.method}</td>
                  <td className="py-2 pr-3 font-mono text-slate-700">{log.endpoint}</td>
                  <td className="py-2 font-bold">{log.status_code}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <Pagination
          page={dbLogs.page}
          totalPages={dbLogs.total_pages}
          total={dbLogs.total}
          onPageChange={setPage}
        />
      </section>

      <section className="card p-5">
        <h2 className="mb-3 font-bold text-slate-900">
          Log Retry &amp; Fallback (logs/retry_fallback.jsonl)
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 uppercase text-slate-500">
                <th className="py-2 pr-3">Waktu</th>
                <th className="py-2 pr-3">Layanan</th>
                <th className="py-2 pr-3">Percobaan</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Fallback</th>
                <th className="py-2">Error</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {retryLogs.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-4 text-center text-slate-500">
                    Belum ada catatan retry atau fallback.
                  </td>
                </tr>
              ) : (
                retryLogs.map((entry, idx) => (
                  <tr key={`${entry.timestamp}-${idx}`}>
                    <td className="py-2 pr-3 text-slate-500">{formatDateTime(entry.timestamp)}</td>
                    <td className="py-2 pr-3 font-semibold">{entry.service_name}</td>
                    <td className="py-2 pr-3">{entry.attempt}</td>
                    <td className="py-2 pr-3">{entry.status}</td>
                    <td className="py-2 pr-3 font-semibold">
                      {entry.fallback_used ? "Ya" : "Tidak"}
                    </td>
                    <td className="py-2 text-slate-600">{entry.error || "-"}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

export default function AuditLogsPage() {
  return (
    <AppShell
      title="Audit Log & Simulasi Sistem"
      subtitle="Statistik MemoryLogTracker (namedtuple, Counter, defaultdict, set) & log permanen PostgreSQL."
      adminOnly
    >
      {() => <AuditLogsContent />}
    </AppShell>
  );
}

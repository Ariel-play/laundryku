"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiFetch, ApiError, downloadAuthenticatedCsv } from "@/services/api";
import { formatRupiah, ORDER_STATUS_LABELS } from "@/services/format";
import type { DailyRevenueItem, StatusCountItem, TopServiceItem } from "@/services/types";

interface ReportPayload {
  revenue: {
    start_date: string | null;
    end_date: string | null;
    total_orders: number;
    total_revenue: number;
    daily_items: DailyRevenueItem[];
  };
  top_services: TopServiceItem[];
  status_summary: StatusCountItem[];
}

function ReportsContent() {
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [data, setData] = useState<ReportPayload | null>(null);
  const [error, setError] = useState("");

  const loadReports = useCallback(async () => {
    setError("");
    const query = new URLSearchParams();
    if (startDate) query.set("start_date", startDate);
    if (endDate) query.set("end_date", endDate);
    try {
      const res = await apiFetch<ReportPayload>(`/api/reports?${query.toString()}`);
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal memuat laporan.");
    }
  }, [startDate, endDate]);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  async function handleExportRevenue() {
    const query = new URLSearchParams();
    if (startDate) query.set("start_date", startDate);
    if (endDate) query.set("end_date", endDate);
    try {
      await downloadAuthenticatedCsv(
        `/api/reports/export/revenue.csv?${query.toString()}`,
        "laporan-pendapatan.csv"
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal ekspor CSV.");
    }
  }

  async function handleExportServices() {
    try {
      await downloadAuthenticatedCsv(
        "/api/reports/export/services.csv",
        "laporan-layanan-terlaris.csv"
      );
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal ekspor CSV.");
    }
  }

  return (
    <div className="space-y-6">
      <section className="card flex flex-wrap items-end gap-3 p-5">
        <div>
          <label className="label-text">Tanggal Mulai</label>
          <input
            type="date"
            className="input-field"
            value={startDate}
            onChange={(e) => setStartDate(e.target.value)}
          />
        </div>
        <div>
          <label className="label-text">Tanggal Akhir</label>
          <input
            type="date"
            className="input-field"
            value={endDate}
            onChange={(e) => setEndDate(e.target.value)}
          />
        </div>
        <button type="button" onClick={loadReports} className="btn-primary">
          Terapkan Filter
        </button>
        <button type="button" onClick={handleExportRevenue} className="btn-secondary">
          Ekspor CSV Pendapatan
        </button>
        <button type="button" onClick={handleExportServices} className="btn-secondary">
          Ekspor CSV Layanan
        </button>
      </section>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {data && (
        <>
          <section className="grid gap-4 sm:grid-cols-2">
            <div className="card p-5">
              <p className="text-xs font-semibold uppercase text-slate-500">
                Total Transaksi Lunas
              </p>
              <p className="mt-2 text-3xl font-extrabold text-slate-900">
                {data.revenue.total_orders}
              </p>
            </div>
            <div className="card p-5">
              <p className="text-xs font-semibold uppercase text-slate-500">
                Total Pendapatan Periode
              </p>
              <p className="mt-2 text-3xl font-extrabold text-emerald-700">
                {formatRupiah(data.revenue.total_revenue)}
              </p>
            </div>
          </section>

          <section className="card p-6">
            <h2 className="mb-3 font-bold text-slate-900">Pendapatan per Tanggal</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                    <th className="py-2 pr-4">Tanggal</th>
                    <th className="py-2 pr-4">Jumlah Pesanan</th>
                    <th className="py-2">Pendapatan</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.revenue.daily_items.length === 0 ? (
                    <tr>
                      <td colSpan={3} className="py-4 text-center text-slate-500">
                        Tidak ada pendapatan pada periode ini.
                      </td>
                    </tr>
                  ) : (
                    data.revenue.daily_items.map((row) => (
                      <tr key={row.date}>
                        <td className="py-2 pr-4">{row.date}</td>
                        <td className="py-2 pr-4">{row.total_orders}</td>
                        <td className="py-2 font-semibold text-emerald-700">
                          {formatRupiah(row.revenue)}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>

          <div className="grid gap-6 lg:grid-cols-2">
            <section className="card p-6">
              <h2 className="mb-3 font-bold text-slate-900">Layanan Terlaris</h2>
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                    <th className="py-2 pr-3">Layanan</th>
                    <th className="py-2 pr-3">Pesanan</th>
                    <th className="py-2 pr-3">Berat (kg)</th>
                    <th className="py-2">Nilai</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {data.top_services.map((svc) => (
                    <tr key={svc.service_id}>
                      <td className="py-2 pr-3 font-semibold">{svc.service_name}</td>
                      <td className="py-2 pr-3">{svc.total_orders}</td>
                      <td className="py-2 pr-3">{svc.total_weight_kg}</td>
                      <td className="py-2 font-semibold">{formatRupiah(svc.total_revenue)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </section>

            <section className="card p-6">
              <h2 className="mb-3 font-bold text-slate-900">Ringkasan Status Pesanan</h2>
              <div className="space-y-2">
                {data.status_summary.map((item) => (
                  <div
                    key={item.status}
                    className="flex justify-between rounded-xl border border-slate-100 bg-slate-50 px-4 py-2 text-sm"
                  >
                    <span>{ORDER_STATUS_LABELS[item.status] || item.status}</span>
                    <span className="font-bold text-slate-900">{item.count}</span>
                  </div>
                ))}
              </div>
            </section>
          </div>
        </>
      )}
    </div>
  );
}

export default function ReportsPage() {
  return (
    <AppShell
      title="Laporan & Ekspor CSV"
      subtitle="Rekapitulasi pendapatan per periode, layanan terlaris, dan ringkasan status."
      adminOnly
    >
      {() => <ReportsContent />}
    </AppShell>
  );
}

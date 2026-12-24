"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiFetch, ApiError } from "@/services/api";
import { formatRupiah, ORDER_STATUS_LABELS } from "@/services/format";
import type { DashboardSummary } from "@/services/types";

function DashboardContent() {
  const [data, setData] = useState<DashboardSummary | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    apiFetch<DashboardSummary>("/api/dashboard")
      .then(setData)
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Gagal memuat dashboard.")
      );
  }, []);

  if (error) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
        {error}
      </div>
    );
  }
  if (!data) {
    return <p className="text-sm text-slate-500">Memuat ringkasan dashboard...</p>;
  }

  const maxRev = Math.max(1, ...data.daily_revenue_7d.map((d) => d.revenue));
  const maxStatus = Math.max(1, ...data.status_summary.map((s) => s.count));

  return (
    <div className="space-y-6">
      <section className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: "Pesanan Hari Ini", value: String(data.today_orders), accent: "text-sky-700" },
          { label: "Pesanan Aktif", value: String(data.active_orders), accent: "text-teal-700" },
          { label: "Total Pelanggan", value: String(data.total_customers), accent: "text-indigo-700" },
          {
            label: "Total Pendapatan Lunas",
            value: formatRupiah(data.total_revenue),
            accent: "text-emerald-700",
          },
        ].map((card) => (
          <div key={card.label} className="card p-5">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
              {card.label}
            </p>
            <p className={`mt-2 text-2xl font-extrabold ${card.accent}`}>{card.value}</p>
          </div>
        ))}
      </section>

      <section className="grid gap-6 lg:grid-cols-2">
        <div className="card p-6">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="font-bold text-slate-900">Pendapatan 7 Hari Terakhir</h2>
            <Link href="/reports" className="text-xs font-semibold text-teal-700 hover:underline">
              Lihat Laporan
            </Link>
          </div>
          <div className="flex h-48 items-end gap-2">
            {data.daily_revenue_7d.map((item) => {
              const pct = Math.max(4, Math.round((item.revenue / maxRev) * 100));
              return (
                <div key={item.date} className="flex flex-1 flex-col items-center gap-1">
                  <span className="text-[10px] font-semibold text-slate-600">
                    {item.total_orders}
                  </span>
                  <div className="flex h-36 w-full items-end rounded-lg bg-slate-100 p-1">
                    <div
                      className="w-full rounded-md bg-teal-600 transition-all"
                      style={{ height: `${item.revenue > 0 ? pct : 3}%` }}
                      title={`${item.date}: ${formatRupiah(item.revenue)} (${item.total_orders} pesanan)`}
                    />
                  </div>
                  <span className="text-[10px] text-slate-500">
                    {item.date.slice(5)}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        <div className="card p-6">
          <h2 className="mb-4 font-bold text-slate-900">Distribusi Pesanan per Status</h2>
          <div className="space-y-3">
            {data.status_summary.map((item) => {
              const pct = Math.round((item.count / maxStatus) * 100);
              return (
                <div key={item.status}>
                  <div className="mb-1 flex justify-between text-xs font-medium">
                    <span className="text-slate-700">
                      {ORDER_STATUS_LABELS[item.status] || item.status}
                    </span>
                    <span className="font-bold text-slate-900">{item.count}</span>
                  </div>
                  <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className="h-full rounded-full bg-sky-600"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </section>

      <section className="card p-6">
        <div className="mb-3 flex items-center justify-between">
          <h2 className="font-bold text-slate-900">Layanan Terlaris</h2>
          <Link href="/orders" className="btn-primary py-1.5 text-xs">
            Kelola Pesanan
          </Link>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <th className="py-2 pr-4">Layanan</th>
                <th className="py-2 pr-4">Jumlah Pesanan</th>
                <th className="py-2 pr-4">Total Berat (kg)</th>
                <th className="py-2">Total Nilai</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.top_services.length === 0 ? (
                <tr>
                  <td colSpan={4} className="py-4 text-center text-slate-500">
                    Belum ada transaksi layanan.
                  </td>
                </tr>
              ) : (
                data.top_services.map((svc) => (
                  <tr key={svc.service_id}>
                    <td className="py-2.5 pr-4 font-semibold text-slate-900">{svc.service_name}</td>
                    <td className="py-2.5 pr-4">{svc.total_orders}</td>
                    <td className="py-2.5 pr-4">{svc.total_weight_kg}</td>
                    <td className="py-2.5 font-semibold text-emerald-700">
                      {formatRupiah(svc.total_revenue)}
                    </td>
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

export default function DashboardPage() {
  return (
    <AppShell
      title="Dashboard Operasional"
      subtitle="Ringkasan pesanan, pendapatan, dan performa layanan LaundryKu."
    >
      {() => <DashboardContent />}
    </AppShell>
  );
}

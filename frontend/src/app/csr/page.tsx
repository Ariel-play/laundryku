"use client";

import { useEffect, useState } from "react";
import { PublicNavbar } from "@/components/PublicNavbar";
import { PublicServiceCatalog } from "@/components/PublicServiceCatalog";
import { apiFetch, ApiError } from "@/services/api";
import type { PublicSummaryData } from "@/services/types";

export default function CsrPage() {
  const [data, setData] = useState<PublicSummaryData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError("");
    apiFetch<PublicSummaryData>("/api/public/summary", { cache: "no-store" })
      .then((res) => {
        if (!active) return;
        setData(res);
      })
      .catch((err) => {
        if (!active) return;
        setError(
          err instanceof ApiError
            ? err.message
            : "Gagal memuat daftar layanan dari server API."
        );
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="min-h-screen bg-slate-50">
      <PublicNavbar />
      <main className="mx-auto max-w-6xl px-4 py-10">
        {loading && (
          <div className="space-y-4">
            <div className="card h-28 animate-pulse bg-slate-200/70 p-6" />
            <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
              {[1, 2, 3].map((idx) => (
                <div key={idx} className="card h-36 animate-pulse bg-slate-200/70 p-5" />
              ))}
            </div>
            <p className="text-center text-sm text-slate-500">
              Mengambil data layanan di browser (Client-Side Rendering)...
            </p>
          </div>
        )}

        {!loading && error && (
          <div className="card border-rose-200 bg-rose-50 p-6 text-center">
            <h1 className="text-lg font-bold text-rose-800">Gagal Memuat Data Layanan</h1>
            <p className="mt-1 text-sm text-rose-700">{error}</p>
            <button
              type="button"
              onClick={() => window.location.reload()}
              className="btn-danger mt-4"
            >
              Muat Ulang
            </button>
          </div>
        )}

        {!loading && !error && data && (
          <PublicServiceCatalog data={data} mode="CSR" />
        )}
      </main>
    </div>
  );
}

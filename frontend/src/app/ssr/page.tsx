import { PublicNavbar } from "@/components/PublicNavbar";
import { PublicServiceCatalog } from "@/components/PublicServiceCatalog";
import type { PublicSummaryData } from "@/services/types";

// Paksa dynamic rendering di server agar setiap request mengambil data terbaru tanpa cache
export const dynamic = "force-dynamic";

async function loadPublicSummary(): Promise<{ data: PublicSummaryData | null; error: string }> {
  const backendUrl = process.env.BACKEND_INTERNAL_URL || "http://localhost:8000";
  try {
    const res = await fetch(`${backendUrl}/api/public/summary`, {
      cache: "no-store",
    });
    if (!res.ok) {
      return {
        data: null,
        error: `Server backend mengembalikan status HTTP ${res.status}.`,
      };
    }
    const data = (await res.json()) as PublicSummaryData;
    return { data, error: "" };
  } catch {
    return {
      data: null,
      error: "Tidak dapat terhubung ke server backend saat rendering SSR.",
    };
  }
}

export default async function SsrPage() {
  const { data, error } = await loadPublicSummary();

  return (
    <div className="min-h-screen bg-slate-50">
      <PublicNavbar />
      <main className="mx-auto max-w-6xl px-4 py-10">
        {data ? (
          <PublicServiceCatalog data={data} mode="SSR" />
        ) : (
          <div className="card border-rose-200 bg-rose-50 p-6 text-center">
            <h1 className="text-lg font-bold text-rose-800">Gagal Memuat Data Layanan (SSR)</h1>
            <p className="mt-1 text-sm text-rose-700">{error}</p>
          </div>
        )}
      </main>
    </div>
  );
}

import { formatDateTime, formatRupiah, ORDER_STATUS_LABELS } from "@/services/format";
import type { PublicSummaryData } from "@/services/types";

/**
 * Komponen tampilan publik yang dipakai bersama oleh halaman /csr dan /ssr
 * agar perbandingan performa CSR vs SSR benar-benar adil.
 */
export function PublicServiceCatalog({
  data,
  mode,
}: {
  data: PublicSummaryData;
  mode: "CSR" | "SSR";
}) {
  return (
    <div className="space-y-8">
      <section className="card p-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <span className="inline-flex rounded-full bg-teal-100 px-3 py-1 text-xs font-semibold text-teal-800">
              Mode Rendering: {mode}
            </span>
            <h2 className="mt-2 text-2xl font-bold text-slate-900">
              Daftar Layanan &amp; Ringkasan Antrean Publik
            </h2>
            <p className="mt-1 text-sm text-slate-600">
              Informasi ini bersifat publik dan tidak menampilkan data pribadi pelanggan.
            </p>
          </div>
          <div className="rounded-2xl bg-slate-900 px-5 py-3 text-right text-white">
            <p className="text-xs text-slate-300">Pesanan Aktif Saat Ini</p>
            <p className="text-3xl font-bold">{data.active_queue_count}</p>
            <p className="text-[11px] text-slate-400">
              Diperbarui: {formatDateTime(data.updated_at)}
            </p>
          </div>
        </div>
      </section>

      <section>
        <h3 className="mb-3 text-lg font-bold text-slate-900">Katalog Layanan LaundryKu</h3>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {data.services.map((service) => (
            <article key={service.id} className="card flex flex-col justify-between p-5">
              <div>
                <h4 className="text-base font-bold text-slate-900">{service.name}</h4>
                <p className="mt-1 text-sm text-slate-600">
                  {service.description || "Perawatan pakaian bersih dan rapi."}
                </p>
              </div>
              <div className="mt-4 flex items-baseline justify-between border-t border-slate-100 pt-3">
                <span className="text-lg font-bold text-teal-700">
                  {formatRupiah(service.price_per_kg)}/kg
                </span>
                <span className="text-xs font-medium text-slate-500">
                  Estimasi {service.estimated_hours} jam
                </span>
              </div>
            </article>
          ))}
        </div>
      </section>

      <section className="card p-6">
        <h3 className="mb-4 text-lg font-bold text-slate-900">Ringkasan Status Antrean</h3>
        <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-4 lg:grid-cols-7">
          {data.queue_by_status.map((item) => (
            <div
              key={item.status}
              className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-center"
            >
              <p className="text-xs font-semibold text-slate-600">
                {ORDER_STATUS_LABELS[item.status] || item.status}
              </p>
              <p className="mt-1 text-2xl font-bold text-slate-900">{item.count}</p>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

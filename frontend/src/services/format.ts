import type { OrderStatus } from "./types";

export const ORDER_STATUS_FLOW: OrderStatus[] = [
  "DITERIMA",
  "DICUCI",
  "DIKERINGKAN",
  "DISETRIKA",
  "SIAP_DIAMBIL",
  "SELESAI",
];

export const ORDER_STATUS_LABELS: Record<string, string> = {
  DITERIMA: "Diterima",
  DICUCI: "Dicuci",
  DIKERINGKAN: "Dikeringkan",
  DISETRIKA: "Disetrika",
  SIAP_DIAMBIL: "Siap Diambil",
  SELESAI: "Selesai",
  DIBATALKAN: "Dibatalkan",
};

export const PAYMENT_METHOD_LABELS: Record<string, string> = {
  TUNAI: "Tunai",
  TRANSFER: "Transfer Bank",
  EWALLET: "Dompet Digital",
};

/** Format angka ke Rupiah Indonesia tanpa desimal. */
export function formatRupiah(amount: number): string {
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(amount || 0);
}

/** Format timestamp ISO menjadi tanggal & jam lokal Indonesia. */
export function formatDateTime(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return new Intl.DateTimeFormat("id-ID", {
    dateStyle: "medium",
    timeStyle: "short",
  }).format(date);
}

/** Menentukan status berikutnya sesuai alur wajib tanpa melompat/mundur. */
export function getNextOrderStatus(current: OrderStatus): OrderStatus | null {
  const idx = ORDER_STATUS_FLOW.indexOf(current);
  if (idx === -1 || idx >= ORDER_STATUS_FLOW.length - 1) return null;
  return ORDER_STATUS_FLOW[idx + 1];
}

export function getStatusBadgeClass(status: string): string {
  switch (status) {
    case "DITERIMA":
      return "bg-sky-100 text-sky-800 border-sky-200";
    case "DICUCI":
      return "bg-indigo-100 text-indigo-800 border-indigo-200";
    case "DIKERINGKAN":
      return "bg-amber-100 text-amber-800 border-amber-200";
    case "DISETRIKA":
      return "bg-violet-100 text-violet-800 border-violet-200";
    case "SIAP_DIAMBIL":
      return "bg-teal-100 text-teal-800 border-teal-200";
    case "SELESAI":
      return "bg-emerald-100 text-emerald-800 border-emerald-200";
    case "DIBATALKAN":
      return "bg-rose-100 text-rose-800 border-rose-200";
    default:
      return "bg-slate-100 text-slate-700 border-slate-200";
  }
}

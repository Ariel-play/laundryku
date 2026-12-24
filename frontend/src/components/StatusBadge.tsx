import { ORDER_STATUS_LABELS, getStatusBadgeClass } from "@/services/format";

export function StatusBadge({ status }: { status: string }) {
  return (
    <span
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold ${getStatusBadgeClass(status)}`}
    >
      {ORDER_STATUS_LABELS[status] || status}
    </span>
  );
}

export function SourceBadge({ source }: { source: "primary" | "fallback" }) {
  if (source === "fallback") {
    return (
      <span className="inline-flex items-center rounded-full border border-amber-300 bg-amber-100 px-2.5 py-0.5 text-xs font-semibold text-amber-800">
        source: fallback
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-xs font-semibold text-emerald-700">
      source: primary
    </span>
  );
}

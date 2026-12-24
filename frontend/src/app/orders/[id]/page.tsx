"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { SourceBadge, StatusBadge } from "@/components/StatusBadge";
import { apiFetch, ApiError } from "@/services/api";
import {
  formatDateTime,
  formatRupiah,
  getNextOrderStatus,
  ORDER_STATUS_LABELS,
  PAYMENT_METHOD_LABELS,
} from "@/services/format";
import type { Order, PaymentMethodCode } from "@/services/types";

function OrderDetailContent() {
  const params = useParams<{ id: string }>();
  const [order, setOrder] = useState<Order | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [statusNote, setStatusNote] = useState("");
  const [payMethod, setPayMethod] = useState<PaymentMethodCode>("TUNAI");
  const [amountPaid, setAmountPaid] = useState("");
  const [refCode, setRefCode] = useState("");
  const [busy, setBusy] = useState(false);

  const loadOrder = useCallback(async () => {
    try {
      const res = await apiFetch<Order>(`/api/orders/${params.id}`);
      setOrder(res);
      setAmountPaid(String(res.total_price));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal memuat detail pesanan.");
    }
  }, [params.id]);

  useEffect(() => {
    loadOrder();
  }, [loadOrder]);

  async function changeStatus(target: string) {
    if (!order) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      const updated = await apiFetch<Order>(`/api/orders/${order.id}/status`, {
        method: "PATCH",
        body: JSON.stringify({ status: target, note: statusNote.trim() }),
      });
      setOrder(updated);
      setStatusNote("");
      setNotice(`Status berhasil diperbarui ke ${ORDER_STATUS_LABELS[target] || target}.`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal mengubah status.");
    } finally {
      setBusy(false);
    }
  }

  async function submitPayment(event: React.FormEvent) {
    event.preventDefault();
    if (!order) return;
    setBusy(true);
    setError("");
    setNotice("");
    try {
      await apiFetch("/api/payments", {
        method: "POST",
        body: JSON.stringify({
          order_id: order.id,
          method: payMethod,
          amount_paid: Number(amountPaid),
          reference_code: refCode.trim() || null,
        }),
      });
      setNotice("Pembayaran berhasil dicatat.");
      setRefCode("");
      await loadOrder();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal memproses pembayaran.");
    } finally {
      setBusy(false);
    }
  }

  if (!order && error) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
        {error}
      </div>
    );
  }
  if (!order) {
    return <p className="text-sm text-slate-500">Memuat detail pesanan...</p>;
  }

  const nextStatus = getNextOrderStatus(order.status);

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link href="/orders" className="btn-secondary text-xs">
          ← Kembali ke Daftar Pesanan
        </Link>
        <Link
          href={`/track?token=${encodeURIComponent(order.tracking_token)}`}
          className="btn-secondary text-xs"
        >
          Buka Halaman Pelacakan Publik
        </Link>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}
      {notice && (
        <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-700">
          {notice}
        </div>
      )}

      <section className="card p-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <p className="text-xs font-semibold uppercase text-slate-500">Kode Pesanan</p>
            <h2 className="text-2xl font-bold text-slate-900">{order.order_code}</h2>
            <p className="mt-1 text-sm text-slate-600">
              Pelanggan:{" "}
              <Link href={`/customers/${order.customer_id}`} className="font-semibold text-teal-700 hover:underline">
                {order.customer_name}
              </Link>{" "}
              ({order.customer_phone})
            </p>
            <p className="mt-1 font-mono text-xs text-slate-500">
              Token UUID: {order.tracking_token}
            </p>
          </div>
          <div className="text-right">
            <StatusBadge status={order.status} />
            <p className="mt-2 text-2xl font-extrabold text-slate-900">
              {formatRupiah(order.total_price)}
            </p>
          </div>
        </div>

        <div className="mt-5 border-t border-slate-100 pt-4">
          <h3 className="text-sm font-bold text-slate-900">Item Layanan</h3>
          {order.items.map((item) => (
            <div key={item.id} className="mt-2 flex justify-between text-sm">
              <span>
                {item.service_name} — {item.weight_kg} kg × {formatRupiah(item.unit_price)}
              </span>
              <span className="font-semibold">{formatRupiah(item.subtotal)}</span>
            </div>
          ))}
          {order.notes && <p className="mt-2 text-xs text-slate-500">Catatan: {order.notes}</p>}
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="card p-6">
          <h3 className="font-bold text-slate-900">Perbarui Status Cucian</h3>
          <p className="mt-1 text-xs text-slate-500">
            Status berjalan berurutan dan tidak dapat melompat/mundur.
          </p>
          {nextStatus && order.status !== "DIBATALKAN" ? (
            <div className="mt-4 space-y-3">
              <input
                className="input-field"
                placeholder="Catatan perpindahan status (opsional)"
                value={statusNote}
                onChange={(e) => setStatusNote(e.target.value)}
                maxLength={200}
              />
              <div className="flex flex-wrap gap-2">
                <button
                  type="button"
                  disabled={busy}
                  onClick={() => changeStatus(nextStatus)}
                  className="btn-primary"
                >
                  Lanjut ke {ORDER_STATUS_LABELS[nextStatus]}
                </button>
                {order.status === "DITERIMA" && (
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => changeStatus("DIBATALKAN")}
                    className="btn-danger"
                  >
                    Batalkan Pesanan
                  </button>
                )}
              </div>
            </div>
          ) : (
            <p className="mt-3 text-sm text-slate-600">
              Pesanan berada pada tahap akhir ({ORDER_STATUS_LABELS[order.status]}).
            </p>
          )}
        </section>

        <section className="card p-6">
          <h3 className="font-bold text-slate-900">Pembayaran</h3>
          {order.payment ? (
            <div className="mt-3 space-y-1 text-sm">
              <p>
                Status: <span className="font-bold text-emerald-700">{order.payment.status}</span>
              </p>
              <p>Metode: {PAYMENT_METHOD_LABELS[order.payment.method] || order.payment.method}</p>
              <p>Tagihan: {formatRupiah(order.payment.amount_due)}</p>
              <p>Dibayar: {formatRupiah(order.payment.amount_paid)}</p>
              <p>Kembalian: {formatRupiah(order.payment.change_amount)}</p>
              {order.payment.reference_code && (
                <p className="font-mono text-xs text-slate-500">
                  Ref: {order.payment.reference_code}
                </p>
              )}
              <p className="text-xs text-slate-500">{formatDateTime(order.payment.paid_at)}</p>
            </div>
          ) : order.status === "DIBATALKAN" ? (
            <p className="mt-3 text-sm text-slate-600">
              Pesanan yang dibatalkan tidak dapat dibayar.
            </p>
          ) : (
            <form onSubmit={submitPayment} className="mt-3 space-y-3">
              <div>
                <label className="label-text">Metode Pembayaran</label>
                <select
                  className="input-field"
                  value={payMethod}
                  onChange={(e) => setPayMethod(e.target.value as PaymentMethodCode)}
                >
                  <option value="TUNAI">Tunai</option>
                  <option value="TRANSFER">Transfer Bank</option>
                  <option value="EWALLET">Dompet Digital (E-Wallet)</option>
                </select>
              </div>
              <div>
                <label className="label-text">Nominal Dibayar (Rp)</label>
                <input
                  type="number"
                  min={order.total_price}
                  className="input-field"
                  value={amountPaid}
                  onChange={(e) => setAmountPaid(e.target.value)}
                  required
                />
              </div>
              {payMethod !== "TUNAI" && (
                <div>
                  <label className="label-text">Kode Referensi (opsional)</label>
                  <input
                    className="input-field"
                    value={refCode}
                    onChange={(e) => setRefCode(e.target.value)}
                    maxLength={64}
                  />
                </div>
              )}
              <button type="submit" disabled={busy} className="btn-primary w-full">
                {busy ? "Memproses..." : "Catat Pembayaran Lunas"}
              </button>
            </form>
          )}
        </section>
      </div>

      <section className="card p-6">
        <h3 className="font-bold text-slate-900">Riwayat Perubahan Status</h3>
        <ol className="mt-3 space-y-2">
          {order.status_history.map((item) => (
            <li
              key={item.id}
              className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-100 bg-slate-50 px-4 py-2 text-sm"
            >
              <div>
                <span className="font-semibold">
                  {ORDER_STATUS_LABELS[item.to_status] || item.to_status}
                </span>
                <span className="ml-2 text-slate-600">
                  ({item.changed_by || "Sistem"}) — {item.note}
                </span>
              </div>
              <span className="text-xs text-slate-500">{formatDateTime(item.changed_at)}</span>
            </li>
          ))}
        </ol>
      </section>

      <section className="card p-6">
        <h3 className="font-bold text-slate-900">Ulasan Pelanggan &amp; Evaluasi AI</h3>
        {order.review ? (
          <div className="mt-3 space-y-3">
            <p className="text-sm">
              <strong>{order.review.reviewer_name}</strong> ({order.review.rating}/5):{" "}
              {order.review.comment}
            </p>
            {order.review.evaluation && (
              <div className="rounded-xl border border-teal-200 bg-teal-50 p-4 text-sm">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-bold text-teal-900">
                    Grade {order.review.evaluation.grade} • Skor{" "}
                    {(order.review.evaluation.similarity_score * 100).toFixed(0)}% (
                    {order.review.evaluation.evaluator_name})
                  </span>
                  <SourceBadge source={order.review.evaluation.source} />
                </div>
                <p className="mt-1 text-slate-700">{order.review.evaluation.notes}</p>
                <p className="mt-1 text-xs text-slate-500">
                  Percobaan: {order.review.evaluation.attempts}×
                </p>
              </div>
            )}
          </div>
        ) : (
          <p className="mt-2 text-sm text-slate-600">
            Belum ada ulasan dari pelanggan untuk pesanan ini.
          </p>
        )}
      </section>
    </div>
  );
}

export default function OrderDetailPage() {
  return (
    <AppShell
      title="Detail Pesanan"
      subtitle="Kelola transisi status berurutan, pembayaran, riwayat, dan evaluasi ulasan."
    >
      {() => <OrderDetailContent />}
    </AppShell>
  );
}

"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Pagination } from "@/components/Pagination";
import { apiFetch, ApiError } from "@/services/api";
import { formatDateTime, formatRupiah, PAYMENT_METHOD_LABELS } from "@/services/format";
import type { Order, Paginated, PaymentListItem, PaymentMethodCode, User } from "@/services/types";

function PaymentsContent({ user }: { user: User }) {
  const isAdmin = user.role === "ADMIN";
  const [data, setData] = useState<Paginated<PaymentListItem>>({
    items: [],
    total: 0,
    page: 1,
    page_size: 10,
    total_pages: 1,
  });
  const [unpaidOrders, setUnpaidOrders] = useState<Order[]>([]);
  const [search, setSearch] = useState("");
  const [methodFilter, setMethodFilter] = useState("");
  const [page, setPage] = useState(1);

  const [orderId, setOrderId] = useState("");
  const [method, setMethod] = useState<PaymentMethodCode>("TUNAI");
  const [amountPaid, setAmountPaid] = useState("");
  const [refCode, setRefCode] = useState("");
  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadPayments = useCallback(async () => {
    try {
      const res = await apiFetch<Paginated<PaymentListItem>>(
        `/api/payments?search=${encodeURIComponent(search)}&method=${encodeURIComponent(methodFilter)}&page=${page}&page_size=10`
      );
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal memuat pembayaran.");
    }
  }, [search, methodFilter, page]);

  const loadUnpaidOrders = useCallback(async () => {
    try {
      const res = await apiFetch<Paginated<Order>>("/api/orders?page=1&page_size=100");
      setUnpaidOrders(
        res.items.filter((o) => !o.payment && o.status !== "DIBATALKAN")
      );
    } catch {
      // Abaikan jika gagal memuat dropdown pesanan
    }
  }, []);

  useEffect(() => {
    loadPayments();
  }, [loadPayments]);

  useEffect(() => {
    loadUnpaidOrders();
  }, [loadUnpaidOrders]);

  const selectedOrder = unpaidOrders.find((o) => String(o.id) === orderId);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setNotice("");
    try {
      await apiFetch("/api/payments", {
        method: "POST",
        body: JSON.stringify({
          order_id: Number(orderId),
          method,
          amount_paid: Number(amountPaid),
          reference_code: refCode.trim() || null,
        }),
      });
      setNotice("Pembayaran berhasil dicatat lunas.");
      setOrderId("");
      setAmountPaid("");
      setRefCode("");
      await Promise.all([loadPayments(), loadUnpaidOrders()]);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal mencatat pembayaran.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(item: PaymentListItem) {
    if (!confirm(`Hapus pembayaran untuk pesanan ${item.order_code}?`)) return;
    setError("");
    setNotice("");
    try {
      await apiFetch(`/api/payments/${item.id}`, { method: "DELETE" });
      setNotice("Pembayaran berhasil dihapus.");
      await Promise.all([loadPayments(), loadUnpaidOrders()]);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal menghapus pembayaran.");
    }
  }

  return (
    <div className="space-y-6">
      <form onSubmit={handleSubmit} className="card p-5">
        <h2 className="mb-3 font-bold text-slate-900">Catat Pembayaran Baru</h2>
        <div className="grid gap-3 md:grid-cols-5">
          <div>
            <label className="label-text">Pesanan Belum Lunas</label>
            <select
              className="input-field"
              value={orderId}
              onChange={(e) => {
                setOrderId(e.target.value);
                const ord = unpaidOrders.find((o) => String(o.id) === e.target.value);
                if (ord) setAmountPaid(String(ord.total_price));
              }}
              required
            >
              <option value="">Pilih pesanan</option>
              {unpaidOrders.map((ord) => (
                <option key={ord.id} value={ord.id}>
                  {ord.order_code} — {ord.customer_name} ({formatRupiah(ord.total_price)})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label-text">Metode</label>
            <select
              className="input-field"
              value={method}
              onChange={(e) => setMethod(e.target.value as PaymentMethodCode)}
            >
              <option value="TUNAI">Tunai</option>
              <option value="TRANSFER">Transfer Bank</option>
              <option value="EWALLET">Dompet Digital</option>
            </select>
          </div>
          <div>
            <label className="label-text">Nominal Dibayar (Rp)</label>
            <input
              type="number"
              min={selectedOrder?.total_price || 1}
              className="input-field"
              value={amountPaid}
              onChange={(e) => setAmountPaid(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="label-text">Referensi (opsional)</label>
            <input
              className="input-field"
              value={refCode}
              onChange={(e) => setRefCode(e.target.value)}
              placeholder="TRF-123..."
              maxLength={64}
            />
          </div>
          <div className="flex flex-col justify-end">
            <button type="submit" disabled={saving} className="btn-primary">
              {saving ? "Memproses..." : "Bayar Lunas"}
            </button>
          </div>
        </div>
      </form>

      <div className="card p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-bold text-slate-900">Riwayat Pembayaran</h2>
          <div className="flex flex-wrap gap-2">
            <input
              className="input-field w-52"
              placeholder="Cari kode / pelanggan..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
            <select
              className="input-field w-40"
              value={methodFilter}
              onChange={(e) => {
                setMethodFilter(e.target.value);
                setPage(1);
              }}
            >
              <option value="">Semua Metode</option>
              <option value="TUNAI">Tunai</option>
              <option value="TRANSFER">Transfer</option>
              <option value="EWALLET">E-Wallet</option>
            </select>
          </div>
        </div>

        {error && (
          <div className="mb-3 rounded-xl border border-rose-200 bg-rose-50 px-3 py-2 text-sm text-rose-700">
            {error}
          </div>
        )}
        {notice && (
          <div className="mb-3 rounded-xl border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-700">
            {notice}
          </div>
        )}

        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <th className="py-2 pr-3">Kode Pesanan</th>
                <th className="py-2 pr-3">Pelanggan</th>
                <th className="py-2 pr-3">Metode</th>
                <th className="py-2 pr-3">Tagihan</th>
                <th className="py-2 pr-3">Dibayar</th>
                <th className="py-2 pr-3">Kembali</th>
                <th className="py-2 pr-3">Waktu</th>
                {isAdmin && <th className="py-2 text-right">Aksi</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.length === 0 ? (
                <tr>
                  <td colSpan={isAdmin ? 8 : 7} className="py-6 text-center text-slate-500">
                    Belum ada riwayat pembayaran.
                  </td>
                </tr>
              ) : (
                data.items.map((item) => (
                  <tr key={item.id}>
                    <td className="py-2.5 pr-3 font-semibold">
                      <Link href={`/orders/${item.order_id}`} className="text-teal-700 hover:underline">
                        {item.order_code}
                      </Link>
                    </td>
                    <td className="py-2.5 pr-3">{item.customer_name}</td>
                    <td className="py-2.5 pr-3">
                      {PAYMENT_METHOD_LABELS[item.method] || item.method}
                    </td>
                    <td className="py-2.5 pr-3">{formatRupiah(item.amount_due)}</td>
                    <td className="py-2.5 pr-3 font-semibold">{formatRupiah(item.amount_paid)}</td>
                    <td className="py-2.5 pr-3">{formatRupiah(item.change_amount)}</td>
                    <td className="py-2.5 pr-3 text-xs text-slate-500">
                      {formatDateTime(item.paid_at)}
                    </td>
                    {isAdmin && (
                      <td className="py-2.5 text-right">
                        <button
                          type="button"
                          onClick={() => handleDelete(item)}
                          className="btn-danger px-2.5 py-1 text-xs"
                        >
                          Hapus
                        </button>
                      </td>
                    )}
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        <Pagination
          page={data.page}
          totalPages={data.total_pages}
          total={data.total}
          onPageChange={setPage}
        />
      </div>
    </div>
  );
}

export default function PaymentsPage() {
  return (
    <AppShell
      title="Manajemen Pembayaran"
      subtitle="Mendukung Tunai, Transfer Bank, dan E-Wallet (tanpa pembayaran ganda)."
    >
      {(user) => <PaymentsContent user={user} />}
    </AppShell>
  );
}

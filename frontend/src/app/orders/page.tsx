"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Pagination } from "@/components/Pagination";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch, ApiError } from "@/services/api";
import { formatDateTime, formatRupiah, ORDER_STATUS_LABELS } from "@/services/format";
import type { Customer, Order, Paginated, Service } from "@/services/types";

function OrdersContent() {
  const [data, setData] = useState<Paginated<Order>>({
    items: [],
    total: 0,
    page: 1,
    page_size: 10,
    total_pages: 1,
  });
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [services, setServices] = useState<Service[]>([]);

  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("");
  const [page, setPage] = useState(1);

  const [customerId, setCustomerId] = useState("");
  const [serviceId, setServiceId] = useState("");
  const [weightKg, setWeightKg] = useState("2");
  const [notes, setNotes] = useState("");
  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadOrders = useCallback(async () => {
    try {
      const res = await apiFetch<Paginated<Order>>(
        `/api/orders?search=${encodeURIComponent(search)}&status=${encodeURIComponent(statusFilter)}&page=${page}&page_size=10`
      );
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal memuat pesanan.");
    }
  }, [search, statusFilter, page]);

  useEffect(() => {
    loadOrders();
  }, [loadOrders]);

  useEffect(() => {
    apiFetch<Paginated<Customer>>("/api/customers?page=1&page_size=100")
      .then((res) => setCustomers(res.items))
      .catch(() => {});
    apiFetch<Paginated<Service>>("/api/services?active_only=true&page=1&page_size=50")
      .then((res) => setServices(res.items))
      .catch(() => {});
  }, []);

  const selectedService = services.find((s) => String(s.id) === serviceId);
  const estimate = selectedService
    ? Number(selectedService.price_per_kg) * Number(weightKg || 0)
    : 0;

  async function handleCreate(event: React.FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setNotice("");
    try {
      const created = await apiFetch<Order>("/api/orders", {
        method: "POST",
        body: JSON.stringify({
          customer_id: Number(customerId),
          service_id: Number(serviceId),
          weight_kg: Number(weightKg),
          notes: notes.trim(),
        }),
      });
      setNotice(
        `Pesanan ${created.order_code} berhasil dibuat! Token: ${created.tracking_token}`
      );
      setWeightKg("2");
      setNotes("");
      await loadOrders();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal membuat pesanan.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(order: Order) {
    if (!confirm(`Hapus pesanan ${order.order_code}?`)) return;
    setError("");
    setNotice("");
    try {
      await apiFetch(`/api/orders/${order.id}`, { method: "DELETE" });
      setNotice("Pesanan berhasil dihapus.");
      await loadOrders();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal menghapus pesanan.");
    }
  }

  function copyToken(token: string) {
    navigator.clipboard?.writeText(token).then(() => {
      setNotice("Token pelacakan UUID berhasil disalin.");
    });
  }

  return (
    <div className="space-y-6">
      <form onSubmit={handleCreate} className="card p-5">
        <h2 className="mb-3 font-bold text-slate-900">Buat Pesanan Baru</h2>
        <div className="grid gap-3 md:grid-cols-5">
          <div>
            <label className="label-text">Pelanggan</label>
            <select
              className="input-field"
              value={customerId}
              onChange={(e) => setCustomerId(e.target.value)}
              required
            >
              <option value="">Pilih pelanggan</option>
              {customers.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.name} ({c.phone})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label-text">Layanan</label>
            <select
              className="input-field"
              value={serviceId}
              onChange={(e) => setServiceId(e.target.value)}
              required
            >
              <option value="">Pilih layanan</option>
              {services.map((s) => (
                <option key={s.id} value={s.id}>
                  {s.name} — {formatRupiah(Number(s.price_per_kg))}/kg
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="label-text">Berat (0,5–50 kg)</label>
            <input
              type="number"
              step="0.5"
              min="0.5"
              max="50"
              className="input-field"
              value={weightKg}
              onChange={(e) => setWeightKg(e.target.value)}
              required
            />
          </div>
          <div>
            <label className="label-text">Catatan (opsional)</label>
            <input
              className="input-field"
              maxLength={200}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Pisahkan baju putih..."
            />
          </div>
          <div className="flex flex-col justify-end">
            <button type="submit" disabled={saving} className="btn-primary">
              {saving ? "Membuat..." : `Buat (${formatRupiah(estimate)})`}
            </button>
          </div>
        </div>
        <p className="mt-2 text-xs text-slate-500">
          * Nominal estimasi hanya referensi tampilan; total harga resmi selalu dihitung backend.
        </p>
      </form>

      <div className="card p-5">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <h2 className="font-bold text-slate-900">Daftar Pesanan</h2>
          <div className="flex flex-wrap gap-2">
            <input
              className="input-field w-56"
              placeholder="Cari kode / pelanggan..."
              value={search}
              onChange={(e) => {
                setSearch(e.target.value);
                setPage(1);
              }}
            />
            <select
              className="input-field w-44"
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value);
                setPage(1);
              }}
            >
              <option value="">Semua Status</option>
              {Object.entries(ORDER_STATUS_LABELS).map(([key, label]) => (
                <option key={key} value={key}>
                  {label}
                </option>
              ))}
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
                <th className="py-2 pr-3">Kode</th>
                <th className="py-2 pr-3">Pelanggan</th>
                <th className="py-2 pr-3">Layanan</th>
                <th className="py-2 pr-3">Total</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Bayar</th>
                <th className="py-2 text-right">Aksi</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-6 text-center text-slate-500">
                    Tidak ada pesanan yang cocok.
                  </td>
                </tr>
              ) : (
                data.items.map((ord) => (
                  <tr key={ord.id}>
                    <td className="py-2.5 pr-3">
                      <Link href={`/orders/${ord.id}`} className="font-semibold text-teal-700 hover:underline">
                        {ord.order_code}
                      </Link>
                      <p className="text-[11px] text-slate-400">
                        {formatDateTime(ord.created_at)}
                      </p>
                    </td>
                    <td className="py-2.5 pr-3 font-medium">{ord.customer_name}</td>
                    <td className="py-2.5 pr-3 text-slate-600">
                      {ord.items[0]?.service_name || "-"} ({ord.items[0]?.weight_kg || 0} kg)
                    </td>
                    <td className="py-2.5 pr-3 font-semibold">{formatRupiah(ord.total_price)}</td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge status={ord.status} />
                    </td>
                    <td className="py-2.5 pr-3 text-xs font-semibold">
                      {ord.payment?.status === "LUNAS" ? (
                        <span className="text-emerald-700">Lunas</span>
                      ) : (
                        <span className="text-amber-700">Belum</span>
                      )}
                    </td>
                    <td className="space-x-1.5 py-2.5 text-right whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => copyToken(ord.tracking_token)}
                        className="btn-secondary px-2 py-1 text-xs"
                      >
                        Token
                      </button>
                      <Link href={`/orders/${ord.id}`} className="btn-secondary px-2.5 py-1 text-xs">
                        Detail
                      </Link>
                      {!ord.payment && (ord.status === "DITERIMA" || ord.status === "DIBATALKAN") && (
                        <button
                          type="button"
                          onClick={() => handleDelete(ord)}
                          className="btn-danger px-2.5 py-1 text-xs"
                        >
                          Hapus
                        </button>
                      )}
                    </td>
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

export default function OrdersPage() {
  return (
    <AppShell
      title="Manajemen Pesanan"
      subtitle="Pencatatan pesanan, filter status cucian, dan salin token pelacakan pelanggan."
    >
      {() => <OrdersContent />}
    </AppShell>
  );
}

"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiFetch, ApiError } from "@/services/api";
import { formatDateTime, formatRupiah } from "@/services/format";
import type { Customer } from "@/services/types";

interface CustomerDetail {
  customer: Customer;
  orders: Array<{
    id: number;
    order_code: string;
    status: string;
    total_price: number;
    is_paid: boolean;
    service_name: string;
    created_at: string;
  }>;
}

function CustomerDetailContent() {
  const params = useParams<{ id: string }>();
  const [data, setData] = useState<CustomerDetail | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    apiFetch<CustomerDetail>(`/api/customers/${params.id}`)
      .then(setData)
      .catch((err) =>
        setError(err instanceof ApiError ? err.message : "Gagal memuat detail pelanggan.")
      );
  }, [params.id]);

  if (error) {
    return (
      <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-700">
        {error}
      </div>
    );
  }
  if (!data) {
    return <p className="text-sm text-slate-500">Memuat detail pelanggan...</p>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <Link href="/customers" className="btn-secondary text-xs">
          ← Kembali ke Daftar Pelanggan
        </Link>
      </div>

      <section className="card p-6">
        <h2 className="text-xl font-bold text-slate-900">{data.customer.name}</h2>
        <div className="mt-3 grid gap-3 text-sm sm:grid-cols-3">
          <div>
            <p className="text-xs font-semibold uppercase text-slate-500">Nomor HP</p>
            <p className="font-mono">{data.customer.phone}</p>
          </div>
          <div>
            <p className="text-xs font-semibold uppercase text-slate-500">Alamat</p>
            <p>{data.customer.address || "-"}</p>
          </div>
          <div>
            <p className="text-xs font-semibold uppercase text-slate-500">Total Pesanan</p>
            <p className="font-bold text-teal-700">{data.orders.length} transaksi</p>
          </div>
        </div>
      </section>

      <section className="card p-6">
        <h3 className="mb-3 font-bold text-slate-900">Riwayat Pesanan</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead>
              <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <th className="py-2 pr-3">Kode</th>
                <th className="py-2 pr-3">Layanan</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 pr-3">Total</th>
                <th className="py-2 pr-3">Pembayaran</th>
                <th className="py-2">Tanggal</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.orders.length === 0 ? (
                <tr>
                  <td colSpan={6} className="py-4 text-center text-slate-500">
                    Pelanggan ini belum memiliki pesanan.
                  </td>
                </tr>
              ) : (
                data.orders.map((order) => (
                  <tr key={order.id}>
                    <td className="py-2.5 pr-3 font-semibold">
                      <Link href={`/orders/${order.id}`} className="text-teal-700 hover:underline">
                        {order.order_code}
                      </Link>
                    </td>
                    <td className="py-2.5 pr-3">{order.service_name}</td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge status={order.status} />
                    </td>
                    <td className="py-2.5 pr-3 font-semibold">{formatRupiah(order.total_price)}</td>
                    <td className="py-2.5 pr-3">{order.is_paid ? "Lunas" : "Belum Lunas"}</td>
                    <td className="py-2.5 text-xs text-slate-500">
                      {formatDateTime(order.created_at)}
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

export default function CustomerDetailPage() {
  return (
    <AppShell
      title="Detail Pelanggan"
      subtitle="Profil lengkap dan seluruh riwayat transaksi cucian pelanggan."
    >
      {() => <CustomerDetailContent />}
    </AppShell>
  );
}

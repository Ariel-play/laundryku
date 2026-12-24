"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Pagination } from "@/components/Pagination";
import { apiFetch, ApiError } from "@/services/api";
import type { Customer, Paginated } from "@/services/types";

function CustomersContent() {
  const [data, setData] = useState<Paginated<Customer>>({
    items: [],
    total: 0,
    page: 1,
    page_size: 10,
    total_pages: 1,
  });
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [editingId, setEditingId] = useState<number | null>(null);
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [address, setAddress] = useState("");
  const [saving, setSaving] = useState(false);

  const loadCustomers = useCallback(async () => {
    setError("");
    try {
      const res = await apiFetch<Paginated<Customer>>(
        `/api/customers?search=${encodeURIComponent(search)}&page=${page}&page_size=10`
      );
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal memuat pelanggan.");
    }
  }, [search, page]);

  useEffect(() => {
    loadCustomers();
  }, [loadCustomers]);

  function resetForm() {
    setEditingId(null);
    setName("");
    setPhone("");
    setAddress("");
  }

  function startEdit(cust: Customer) {
    setEditingId(cust.id);
    setName(cust.name);
    setPhone(cust.phone);
    setAddress(cust.address);
    setNotice("");
    setError("");
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setNotice("");
    try {
      if (editingId) {
        await apiFetch(`/api/customers/${editingId}`, {
          method: "PUT",
          body: JSON.stringify({ name, phone, address }),
        });
        setNotice("Data pelanggan berhasil diperbarui.");
      } else {
        await apiFetch("/api/customers", {
          method: "POST",
          body: JSON.stringify({ name, phone, address }),
        });
        setNotice("Pelanggan baru berhasil ditambahkan.");
      }
      resetForm();
      await loadCustomers();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal menyimpan pelanggan.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(cust: Customer) {
    if (!confirm(`Hapus pelanggan "${cust.name}"?`)) return;
    setError("");
    setNotice("");
    try {
      await apiFetch(`/api/customers/${cust.id}`, { method: "DELETE" });
      setNotice("Pelanggan berhasil dihapus.");
      await loadCustomers();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal menghapus pelanggan.");
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <form onSubmit={handleSubmit} className="card h-fit space-y-3 p-5">
        <h2 className="font-bold text-slate-900">
          {editingId ? "Edit Pelanggan" : "Tambah Pelanggan"}
        </h2>
        <div>
          <label className="label-text">Nama Lengkap (min. 3 karakter)</label>
          <input
            className="input-field"
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
            minLength={3}
          />
        </div>
        <div>
          <label className="label-text">Nomor HP (10–13 digit angka)</label>
          <input
            className="input-field"
            value={phone}
            onChange={(e) => setPhone(e.target.value.replace(/\D/g, ""))}
            required
            minLength={10}
            maxLength={13}
            placeholder="081234567890"
          />
        </div>
        <div>
          <label className="label-text">Alamat</label>
          <textarea
            rows={2}
            className="input-field"
            value={address}
            onChange={(e) => setAddress(e.target.value)}
          />
        </div>
        <div className="flex gap-2">
          <button type="submit" disabled={saving} className="btn-primary flex-1">
            {saving ? "Menyimpan..." : editingId ? "Perbarui" : "Simpan"}
          </button>
          {editingId && (
            <button type="button" onClick={resetForm} className="btn-secondary">
              Batal
            </button>
          )}
        </div>
      </form>

      <div className="card p-5 lg:col-span-2">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-bold text-slate-900">Daftar Pelanggan</h2>
          <input
            className="input-field max-w-xs"
            placeholder="Cari nama atau nomor HP..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
          />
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
                <th className="py-2 pr-3">Nama</th>
                <th className="py-2 pr-3">No. HP</th>
                <th className="py-2 pr-3">Alamat</th>
                <th className="py-2 text-right">Aksi</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.length === 0 ? (
                <tr>
                  <td colSpan={4} className="py-6 text-center text-slate-500">
                    Tidak ada data pelanggan.
                  </td>
                </tr>
              ) : (
                data.items.map((cust) => (
                  <tr key={cust.id}>
                    <td className="py-2.5 pr-3 font-semibold text-slate-900">
                      <Link href={`/customers/${cust.id}`} className="hover:text-teal-700 hover:underline">
                        {cust.name}
                      </Link>
                    </td>
                    <td className="py-2.5 pr-3 font-mono text-xs">{cust.phone}</td>
                    <td className="py-2.5 pr-3 text-slate-600">{cust.address || "-"}</td>
                    <td className="space-x-1.5 py-2.5 text-right whitespace-nowrap">
                      <Link href={`/customers/${cust.id}`} className="btn-secondary px-2.5 py-1 text-xs">
                        Detail
                      </Link>
                      <button
                        type="button"
                        onClick={() => startEdit(cust)}
                        className="btn-secondary px-2.5 py-1 text-xs"
                      >
                        Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(cust)}
                        className="btn-danger px-2.5 py-1 text-xs"
                      >
                        Hapus
                      </button>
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

export default function CustomersPage() {
  return (
    <AppShell
      title="Manajemen Pelanggan"
      subtitle="Tambah, cari, perbarui, dan lihat riwayat transaksi setiap pelanggan."
    >
      {() => <CustomersContent />}
    </AppShell>
  );
}

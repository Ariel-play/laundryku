"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiFetch, ApiError } from "@/services/api";
import { formatRupiah } from "@/services/format";
import type { Paginated, Service, User } from "@/services/types";

function ServicesContent({ user }: { user: User }) {
  const isAdmin = user.role === "ADMIN";
  const [services, setServices] = useState<Service[]>([]);
  const [search, setSearch] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const [editingId, setEditingId] = useState<number | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [pricePerKg, setPricePerKg] = useState("8000");
  const [estimatedHours, setEstimatedHours] = useState("24");
  const [isActive, setIsActive] = useState(true);
  const [saving, setSaving] = useState(false);

  const loadServices = useCallback(async () => {
    try {
      const res = await apiFetch<Paginated<Service>>(
        `/api/services?search=${encodeURIComponent(search)}&page=1&page_size=50`
      );
      setServices(res.items);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal memuat layanan.");
    }
  }, [search]);

  useEffect(() => {
    loadServices();
  }, [loadServices]);

  function resetForm() {
    setEditingId(null);
    setName("");
    setDescription("");
    setPricePerKg("8000");
    setEstimatedHours("24");
    setIsActive(true);
  }

  function startEdit(svc: Service) {
    setEditingId(svc.id);
    setName(svc.name);
    setDescription(svc.description);
    setPricePerKg(String(svc.price_per_kg));
    setEstimatedHours(String(svc.estimated_hours));
    setIsActive(svc.is_active);
    setError("");
    setNotice("");
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setNotice("");
    const payload = {
      name,
      description,
      price_per_kg: Number(pricePerKg),
      estimated_hours: Number(estimatedHours),
      ...(editingId ? { is_active: isActive } : {}),
    };
    try {
      if (editingId) {
        await apiFetch(`/api/services/${editingId}`, {
          method: "PUT",
          body: JSON.stringify(payload),
        });
        setNotice("Layanan berhasil diperbarui.");
      } else {
        await apiFetch("/api/services", {
          method: "POST",
          body: JSON.stringify(payload),
        });
        setNotice("Layanan baru berhasil ditambahkan.");
      }
      resetForm();
      await loadServices();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal menyimpan layanan.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(svc: Service) {
    if (!confirm(`Hapus layanan "${svc.name}"?`)) return;
    setError("");
    setNotice("");
    try {
      await apiFetch(`/api/services/${svc.id}`, { method: "DELETE" });
      setNotice("Layanan berhasil dihapus.");
      await loadServices();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal menghapus layanan.");
    }
  }

  return (
    <div className={`grid gap-6 ${isAdmin ? "lg:grid-cols-3" : ""}`}>
      {isAdmin && (
        <form onSubmit={handleSubmit} className="card h-fit space-y-3 p-5">
          <h2 className="font-bold text-slate-900">
            {editingId ? "Edit Layanan" : "Tambah Layanan"}
          </h2>
          <div>
            <label className="label-text">Nama Layanan</label>
            <input
              className="input-field"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
              minLength={3}
            />
          </div>
          <div>
            <label className="label-text">Deskripsi</label>
            <textarea
              rows={2}
              className="input-field"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
          </div>
          <div className="grid grid-cols-2 gap-2">
            <div>
              <label className="label-text">Harga / kg (Rp)</label>
              <input
                type="number"
                min={100}
                className="input-field"
                value={pricePerKg}
                onChange={(e) => setPricePerKg(e.target.value)}
                required
              />
            </div>
            <div>
              <label className="label-text">Estimasi (Jam)</label>
              <input
                type="number"
                min={1}
                className="input-field"
                value={estimatedHours}
                onChange={(e) => setEstimatedHours(e.target.value)}
                required
              />
            </div>
          </div>
          {editingId && (
            <label className="flex items-center gap-2 text-sm text-slate-700">
              <input
                type="checkbox"
                checked={isActive}
                onChange={(e) => setIsActive(e.target.checked)}
              />
              Layanan Aktif
            </label>
          )}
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
      )}

      <div className={`card p-5 ${isAdmin ? "lg:col-span-2" : ""}`}>
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-bold text-slate-900">Daftar Layanan Laundry</h2>
          <input
            className="input-field max-w-xs"
            placeholder="Cari layanan..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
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
                <th className="py-2 pr-3">Layanan</th>
                <th className="py-2 pr-3">Tarif / kg</th>
                <th className="py-2 pr-3">Estimasi</th>
                <th className="py-2 pr-3">Status</th>
                {isAdmin && <th className="py-2 text-right">Aksi</th>}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {services.map((svc) => (
                <tr key={svc.id}>
                  <td className="py-2.5 pr-3">
                    <p className="font-semibold text-slate-900">{svc.name}</p>
                    <p className="text-xs text-slate-500">{svc.description}</p>
                  </td>
                  <td className="py-2.5 pr-3 font-semibold text-teal-700">
                    {formatRupiah(Number(svc.price_per_kg))}
                  </td>
                  <td className="py-2.5 pr-3">{svc.estimated_hours} jam</td>
                  <td className="py-2.5 pr-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
                        svc.is_active
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-slate-200 text-slate-600"
                      }`}
                    >
                      {svc.is_active ? "Aktif" : "Nonaktif"}
                    </span>
                  </td>
                  {isAdmin && (
                    <td className="space-x-1.5 py-2.5 text-right whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => startEdit(svc)}
                        className="btn-secondary px-2.5 py-1 text-xs"
                      >
                        Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => handleDelete(svc)}
                        className="btn-danger px-2.5 py-1 text-xs"
                      >
                        Hapus
                      </button>
                    </td>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

export default function ServicesPage() {
  return (
    <AppShell
      title="Katalog Layanan"
      subtitle="Daftar tarif resmi per kilogram (perubahan hanya dapat dilakukan Admin)."
    >
      {(user) => <ServicesContent user={user} />}
    </AppShell>
  );
}

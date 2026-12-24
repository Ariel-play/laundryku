"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { Pagination } from "@/components/Pagination";
import { apiFetch, ApiError } from "@/services/api";
import type { Paginated, User, UserRole } from "@/services/types";

function UsersContent({ currentUser }: { currentUser: User }) {
  const [data, setData] = useState<Paginated<User>>({
    items: [],
    total: 0,
    page: 1,
    page_size: 10,
    total_pages: 1,
  });
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);

  const [editingId, setEditingId] = useState<number | null>(null);
  const [fullName, setFullName] = useState("");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [role, setRole] = useState<UserRole>("KASIR");
  const [isActive, setIsActive] = useState(true);
  const [saving, setSaving] = useState(false);

  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  const loadUsers = useCallback(async () => {
    try {
      const res = await apiFetch<Paginated<User>>(
        `/api/users?search=${encodeURIComponent(search)}&page=${page}&page_size=10`
      );
      setData(res);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal memuat daftar user.");
    }
  }, [search, page]);

  useEffect(() => {
    loadUsers();
  }, [loadUsers]);

  function resetForm() {
    setEditingId(null);
    setFullName("");
    setUsername("");
    setEmail("");
    setPassword("");
    setRole("KASIR");
    setIsActive(true);
  }

  function startEdit(u: User) {
    setEditingId(u.id);
    setFullName(u.full_name);
    setUsername(u.username);
    setEmail(u.email);
    setPassword("");
    setRole(u.role);
    setIsActive(u.is_active);
    setError("");
    setNotice("");
  }

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError("");
    setNotice("");
    try {
      if (editingId) {
        await apiFetch(`/api/users/${editingId}`, {
          method: "PUT",
          body: JSON.stringify({
            full_name: fullName,
            email,
            role,
            is_active: isActive,
            ...(password ? { password } : {}),
          }),
        });
        setNotice("Data user berhasil diperbarui.");
      } else {
        await apiFetch("/api/users", {
          method: "POST",
          body: JSON.stringify({
            full_name: fullName,
            username,
            email,
            password,
            role,
          }),
        });
        setNotice("Akun user baru berhasil dibuat.");
      }
      resetForm();
      await loadUsers();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal menyimpan user.");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(u: User) {
    if (!confirm(`Hapus akun "${u.username}"?`)) return;
    setError("");
    setNotice("");
    try {
      await apiFetch(`/api/users/${u.id}`, { method: "DELETE" });
      setNotice("Akun berhasil dihapus.");
      await loadUsers();
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Gagal menghapus akun.");
    }
  }

  return (
    <div className="grid gap-6 lg:grid-cols-3">
      <form onSubmit={handleSubmit} className="card h-fit space-y-3 p-5">
        <h2 className="font-bold text-slate-900">
          {editingId ? "Edit User" : "Tambah User"}
        </h2>
        <div>
          <label className="label-text">Nama Lengkap</label>
          <input
            className="input-field"
            value={fullName}
            onChange={(e) => setFullName(e.target.value)}
            required
            minLength={3}
          />
        </div>
        {!editingId && (
          <div>
            <label className="label-text">Username</label>
            <input
              className="input-field"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              minLength={3}
            />
          </div>
        )}
        <div>
          <label className="label-text">Email</label>
          <input
            type="email"
            className="input-field"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </div>
        <div>
          <label className="label-text">
            {editingId ? "Password Baru (opsional)" : "Password (min. 6 karakter)"}
          </label>
          <input
            type="password"
            className="input-field"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required={!editingId}
            minLength={editingId ? 0 : 6}
          />
        </div>
        <div>
          <label className="label-text">Peran</label>
          <select
            className="input-field"
            value={role}
            onChange={(e) => setRole(e.target.value as UserRole)}
          >
            <option value="KASIR">Kasir</option>
            <option value="ADMIN">Admin</option>
          </select>
        </div>
        {editingId && (
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input
              type="checkbox"
              checked={isActive}
              onChange={(e) => setIsActive(e.target.checked)}
            />
            Akun Aktif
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

      <div className="card p-5 lg:col-span-2">
        <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
          <h2 className="font-bold text-slate-900">Daftar Akun Staf</h2>
          <input
            className="input-field max-w-xs"
            placeholder="Cari nama, username, email..."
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
                <th className="py-2 pr-3">Username</th>
                <th className="py-2 pr-3">Peran</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 text-right">Aksi</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {data.items.map((u) => (
                <tr key={u.id}>
                  <td className="py-2.5 pr-3">
                    <p className="font-semibold text-slate-900">{u.full_name}</p>
                    <p className="text-xs text-slate-500">{u.email}</p>
                  </td>
                  <td className="py-2.5 pr-3 font-mono text-xs">{u.username}</td>
                  <td className="py-2.5 pr-3 font-semibold">{u.role}</td>
                  <td className="py-2.5 pr-3">
                    <span
                      className={`rounded-full px-2 py-0.5 text-xs font-semibold ${
                        u.is_active
                          ? "bg-emerald-100 text-emerald-800"
                          : "bg-slate-200 text-slate-600"
                      }`}
                    >
                      {u.is_active ? "Aktif" : "Nonaktif"}
                    </span>
                  </td>
                  <td className="space-x-1.5 py-2.5 text-right whitespace-nowrap">
                    <button
                      type="button"
                      onClick={() => startEdit(u)}
                      className="btn-secondary px-2.5 py-1 text-xs"
                    >
                      Edit
                    </button>
                    {u.id !== currentUser.id && (
                      <button
                        type="button"
                        onClick={() => handleDelete(u)}
                        className="btn-danger px-2.5 py-1 text-xs"
                      >
                        Hapus
                      </button>
                    )}
                  </td>
                </tr>
              ))}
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

export default function UsersPage() {
  return (
    <AppShell
      title="Manajemen User"
      subtitle="Kelola akun Admin dan Kasir LaundryKu."
      adminOnly
    >
      {(user) => <UsersContent currentUser={user} />}
    </AppShell>
  );
}

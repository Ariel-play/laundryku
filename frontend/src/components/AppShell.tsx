"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { apiFetch } from "@/services/api";
import type { User } from "@/services/types";

interface NavItem {
  href: string;
  label: string;
  adminOnly?: boolean;
}

const NAV_ITEMS: NavItem[] = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/orders", label: "Pesanan" },
  { href: "/customers", label: "Pelanggan" },
  { href: "/payments", label: "Pembayaran" },
  { href: "/services", label: "Layanan" },
  { href: "/monitoring", label: "Monitoring" },
  { href: "/reports", label: "Laporan", adminOnly: true },
  { href: "/audit-logs", label: "Audit Log", adminOnly: true },
  { href: "/users", label: "Kelola User", adminOnly: true },
];

export function AppShell({
  title,
  subtitle,
  children,
  adminOnly = false,
}: {
  title: string;
  subtitle?: string;
  children: (user: User) => React.ReactNode;
  adminOnly?: boolean;
}) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    let active = true;
    apiFetch<User>("/api/auth/me")
      .then((me) => {
        if (!active) return;
        setUser(me);
        setLoading(false);
      })
      .catch(() => {
        if (!active) return;
        router.replace("/login");
      });
    return () => {
      active = false;
    };
  }, [router]);

  async function handleLogout() {
    try {
      await apiFetch("/api/auth/logout", { method: "POST" });
    } finally {
      router.replace("/login");
    }
  }

  if (loading || !user) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-600">
        Memuat sesi LaundryKu...
      </div>
    );
  }

  if (adminOnly && user.role !== "ADMIN") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
        <div className="card max-w-md p-6 text-center">
          <h1 className="text-lg font-bold text-slate-900">Akses Terbatas</h1>
          <p className="mt-2 text-sm text-slate-600">
            Halaman ini hanya dapat diakses oleh pengguna dengan peran Admin.
          </p>
          <Link href="/dashboard" className="btn-primary mt-4">
            Kembali ke Dashboard
          </Link>
        </div>
      </div>
    );
  }

  const visibleItems = NAV_ITEMS.filter(
    (item) => !item.adminOnly || user.role === "ADMIN"
  );

  return (
    <div className="min-h-screen bg-slate-50 md:flex">
      {/* Sidebar desktop / drawer mobile */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 w-64 transform border-r border-slate-200 bg-white transition-transform md:static md:translate-x-0 ${
          menuOpen ? "translate-x-0" : "-translate-x-full"
        }`}
      >
        <div className="flex h-full flex-col">
          <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
            <Link href="/dashboard" className="flex items-center gap-2 font-bold text-slate-900">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-teal-600 text-xs text-white">
                LK
              </span>
              <span>LaundryKu</span>
            </Link>
            <button
              type="button"
              className="rounded-lg p-1 text-slate-500 md:hidden"
              onClick={() => setMenuOpen(false)}
              aria-label="Tutup menu"
            >
              ✕
            </button>
          </div>
          <nav className="flex-1 space-y-1 overflow-y-auto p-3">
            {visibleItems.map((item) => {
              const active =
                pathname === item.href || pathname.startsWith(`${item.href}/`);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMenuOpen(false)}
                  className={`block rounded-xl px-3.5 py-2.5 text-sm font-medium transition ${
                    active
                      ? "bg-teal-50 text-teal-800"
                      : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
                  }`}
                >
                  {item.label}
                </Link>
              );
            })}
          </nav>
          <div className="border-t border-slate-200 p-4">
            <p className="text-sm font-semibold text-slate-900">{user.full_name}</p>
            <p className="text-xs text-slate-500">
              @{user.username} • {user.role}
            </p>
            <div className="mt-3 flex gap-2">
              <Link href="/track" className="btn-secondary flex-1 py-1.5 text-xs">
                Cek Token
              </Link>
              <button
                type="button"
                onClick={handleLogout}
                className="btn-danger flex-1 py-1.5 text-xs"
              >
                Keluar
              </button>
            </div>
          </div>
        </div>
      </aside>

      {/* Backdrop mobile */}
      {menuOpen && (
        <div
          className="fixed inset-0 z-30 bg-slate-900/30 md:hidden"
          onClick={() => setMenuOpen(false)}
        />
      )}

      {/* Konten utama */}
      <div className="flex-1">
        <header className="border-b border-slate-200 bg-white px-4 py-4 md:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm text-slate-700 md:hidden"
              onClick={() => setMenuOpen(true)}
            >
              Menu
            </button>
            <div>
              <h1 className="text-xl font-bold text-slate-900">{title}</h1>
              {subtitle && <p className="text-sm text-slate-500">{subtitle}</p>}
            </div>
          </div>
        </header>
        <main className="mx-auto max-w-6xl p-4 md:p-8">{children(user)}</main>
      </div>
    </div>
  );
}

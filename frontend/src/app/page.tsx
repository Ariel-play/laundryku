"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { PublicNavbar } from "@/components/PublicNavbar";

export default function HomePage() {
  const router = useRouter();
  const [token, setToken] = useState("");

  function handleTrack(event: React.FormEvent) {
    event.preventDefault();
    const cleaned = token.trim();
    if (!cleaned) return;
    router.push(`/track?token=${encodeURIComponent(cleaned)}`);
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <PublicNavbar />
      <main className="mx-auto max-w-6xl px-4 py-12 md:py-16">
        <section className="grid items-center gap-10 lg:grid-cols-2">
          <div>
            <span className="inline-flex rounded-full bg-teal-100 px-3 py-1 text-xs font-semibold text-teal-800">
              Terintegrasi • Transparan • Real-Time
            </span>
            <h1 className="mt-4 text-4xl font-extrabold tracking-tight text-slate-900 md:text-5xl">
              Kelola Laundry Lebih Rapi, Lacak Cucian Tanpa Menunggu
            </h1>
            <p className="mt-4 text-base leading-relaxed text-slate-600">
              LaundryKu menggantikan pencatatan buku nota manual dengan perhitungan biaya otomatis,
              alur status cucian terstruktur, token pelacakan UUID unik, monitoring real-time,
              dan evaluasi ulasan pelanggan otomatis.
            </p>
            <div className="mt-6 flex flex-wrap gap-3">
              <Link href="/track" className="btn-primary px-5 py-2.5">
                Cek Status Cucian
              </Link>
              <Link href="/ssr" className="btn-secondary px-5 py-2.5">
                Lihat Daftar Harga
              </Link>
              <Link href="/login" className="btn-secondary px-5 py-2.5">
                Portal Admin &amp; Kasir
              </Link>
            </div>
          </div>

          <div className="card p-6 md:p-8">
            <h2 className="text-lg font-bold text-slate-900">
              Lacak Pesanan dengan Token UUID
            </h2>
            <p className="mt-1 text-sm text-slate-600">
              Masukkan token pelacakan dari struk nota Anda tanpa perlu login.
            </p>
            <form onSubmit={handleTrack} className="mt-5 space-y-3">
              <label htmlFor="quick-token" className="label-text">
                Token Pelacakan UUID
              </label>
              <input
                id="quick-token"
                type="text"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                placeholder="Contoh: 11111111-1111-4111-8111-111111111111"
                className="input-field font-mono text-xs"
              />
              <button type="submit" className="btn-primary w-full py-2.5">
                Lacak Sekarang
              </button>
            </form>
            <p className="mt-4 text-xs text-slate-500">
              Setelah cucian berstatus <strong>Selesai</strong>, Anda juga dapat memberi ulasan
              langsung di halaman pelacakan.
            </p>
          </div>
        </section>

        <section className="mt-14 grid gap-4 md:grid-cols-3">
          {[
            {
              title: "Alur Status Jelas",
              desc: "Diterima → Dicuci → Dikeringkan → Disetrika → Siap Diambil → Selesai tanpa melompat.",
            },
            {
              title: "Biaya Akurat Otomatis",
              desc: "Total harga selalu dihitung server dari tarif resmi layanan dan berat cucian (0,5–50 kg).",
            },
            {
              title: "Monitoring Real-Time",
              desc: "Staf memantau antrean aktif langsung lewat WebSocket Socket.IO setiap 5 detik.",
            },
          ].map((feat) => (
            <div key={feat.title} className="card p-5">
              <h3 className="font-bold text-slate-900">{feat.title}</h3>
              <p className="mt-1.5 text-sm text-slate-600">{feat.desc}</p>
            </div>
          ))}
        </section>
      </main>
    </div>
  );
}

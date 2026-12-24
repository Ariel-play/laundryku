import type { Metadata } from "next";
import "@/styles/globals.css";

export const metadata: Metadata = {
  title: "LaundryKu — Sistem Manajemen Laundry Terintegrasi",
  description:
    "Aplikasi manajemen operasional laundry, pelacakan cucian token UUID, monitoring real-time, dan evaluasi ulasan otomatis.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="id">
      <body className="min-h-screen bg-slate-50 text-slate-900">{children}</body>
    </html>
  );
}

"use client";

import { useEffect, useState } from "react";
import { io, type Socket } from "socket.io-client";
import { AppShell } from "@/components/AppShell";
import { PublicNavbar } from "@/components/PublicNavbar";
import { apiFetch } from "@/services/api";
import { formatDateTime, ORDER_STATUS_LABELS } from "@/services/format";
import type { StatusCountItem } from "@/services/types";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL || "http://localhost:4000";

interface ActivityMessage {
  formatted: string;
  sender: string;
  message: string;
  timestamp: string;
}

interface QueueSummary {
  updated_at: string;
  source: string;
  active_queue_count: number;
  queue_by_status: StatusCountItem[];
}

export default function MonitoringPage() {
  const [connected, setConnected] = useState(false);
  const [statusText, setStatusText] = useState("Menghubungkan...");
  const [onlineCount, setOnlineCount] = useState(0);
  const [messages, setMessages] = useState<ActivityMessage[]>([]);
  const [queueSummary, setQueueSummary] = useState<QueueSummary | null>(null);
  const [draft, setDraft] = useState("");
  const [socketRef, setSocketRef] = useState<Socket | null>(null);
  const [isStaff, setIsStaff] = useState(false);

  // Jika sudah login, tampilkan halaman di dalam sidebar staf
  useEffect(() => {
    apiFetch("/api/auth/me")
      .then(() => setIsStaff(true))
      .catch(() => setIsStaff(false));
  }, []);

  useEffect(() => {
    const socket = io(WS_URL, {
      transports: ["websocket", "polling"],
      reconnectionAttempts: 10,
    });
    setSocketRef(socket);

    socket.on("connect", () => {
      setConnected(true);
      setStatusText("Terhubung");
    });
    socket.on("disconnect", () => {
      setConnected(false);
      setStatusText("Terputus");
    });
    socket.on("connect_error", () => {
      setConnected(false);
      setStatusText("Gagal terhubung ke server WebSocket");
    });
    socket.on("clients:count", (payload: { onlineCount: number }) => {
      setOnlineCount(Number(payload?.onlineCount || 0));
    });
    socket.on("activity:history", (history: ActivityMessage[]) => {
      if (Array.isArray(history)) setMessages(history);
    });
    socket.on("activity:message", (msg: ActivityMessage) => {
      setMessages((prev) => [msg, ...prev].slice(0, 50));
    });
    socket.on("queue:summary", (summary: QueueSummary) => {
      setQueueSummary(summary);
    });

    return () => {
      socket.disconnect();
    };
  }, []);

  function handleSend(event: React.FormEvent) {
    event.preventDefault();
    if (!socketRef || !connected || !draft.trim()) return;
    socketRef.emit("activity:send", { message: draft.trim() });
    setDraft("");
  }

  const content = (
    <div className="space-y-6">
        <section className="card flex flex-wrap items-center justify-between gap-4 p-6">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">
              Monitoring Real-Time LaundryKu
            </h1>
            <p className="mt-1 text-sm text-slate-600">
              Pembaruan otomatis setiap 5 detik melalui Socket.IO (terintegrasi event perubahan status FastAPI).
            </p>
          </div>
          <div className="flex flex-wrap gap-3">
            <div className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-2 text-center">
              <p className="text-[11px] font-semibold uppercase text-slate-500">Status Koneksi</p>
              <p
                className={`text-sm font-bold ${
                  connected ? "text-emerald-700" : "text-rose-700"
                }`}
              >
                {connected ? "● " : "○ "}
                {statusText}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-slate-50 px-4 py-2 text-center">
              <p className="text-[11px] font-semibold uppercase text-slate-500">Klien Online</p>
              <p className="text-2xl font-extrabold text-teal-700">{onlineCount}</p>
            </div>
          </div>
        </section>

        <section className="card p-6">
          <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-bold text-slate-900">
                Ringkasan Antrean Otomatis (Interval 5 Detik)
              </h2>
              {queueSummary && (
                <p className="text-xs text-slate-500">
                  Pembaruan terakhir: {formatDateTime(queueSummary.updated_at)}
                </p>
              )}
            </div>
            {queueSummary && (
              <span
                className={`rounded-full px-3 py-1 text-xs font-semibold ${
                  queueSummary.source === "simulasi"
                    ? "bg-amber-100 text-amber-800"
                    : "bg-emerald-100 text-emerald-800"
                }`}
              >
                Sumber: {queueSummary.source === "simulasi" ? "simulasi" : "database"}
              </span>
            )}
          </div>

          {queueSummary ? (
            <div className="grid gap-3 sm:grid-cols-2 md:grid-cols-4 lg:grid-cols-7">
              {queueSummary.queue_by_status.map((item) => (
                <div
                  key={item.status}
                  className="rounded-xl border border-slate-200 bg-slate-50 p-3 text-center"
                >
                  <p className="text-xs font-semibold text-slate-600">
                    {ORDER_STATUS_LABELS[item.status] || item.status}
                  </p>
                  <p className="mt-1 text-2xl font-bold text-slate-900">{item.count}</p>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-slate-500">Menunggu data otomatis pertama dari server...</p>
          )}
        </section>

        <section className="card p-6">
          <h2 className="mb-3 font-bold text-slate-900">
            Riwayat Pesan &amp; Perubahan Status
          </h2>
          <form onSubmit={handleSend} className="mb-4 flex flex-col gap-2 sm:flex-row">
            <input
              className="input-field"
              value={draft}
              onChange={(e) => setDraft(e.target.value)}
              placeholder="Kirim pesan uji (contoh: Data berhasil diperbarui.)"
              disabled={!connected}
            />
            <button type="submit" disabled={!connected} className="btn-primary shrink-0">
              Kirim Pesan
            </button>
          </form>

          <div className="max-h-96 space-y-2 overflow-y-auto rounded-xl border border-slate-200 bg-slate-900 p-4 font-mono text-xs text-slate-100">
            {messages.length === 0 ? (
              <p className="text-slate-400">Belum ada aktivitas masuk.</p>
            ) : (
              messages.map((msg, idx) => (
                <div key={`${msg.timestamp}-${idx}`} className="border-b border-slate-800 pb-1.5">
                  {msg.formatted}
                </div>
              ))
            )}
          </div>
        </section>
    </div>
  );

  if (isStaff) {
    return (
      <AppShell title="Monitoring" subtitle="Aktivitas dan antrean secara real-time">
        {() => content}
      </AppShell>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <PublicNavbar />
      <main className="mx-auto max-w-6xl px-4 py-10">{content}</main>
    </div>
  );
}

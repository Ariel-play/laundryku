const path = require("path");
const http = require("http");
const express = require("express");
const cors = require("cors");
const { Server } = require("socket.io");
const dotenv = require("dotenv");
const {
  formatTimestampMessage,
  verifyInternalToken,
  buildSimulationSummary,
} = require("./helpers");

// Muat file .env di root proyek agar WS_INTERNAL_TOKEN & CORS_ORIGINS konsisten
dotenv.config({ path: path.resolve(__dirname, "..", ".env") });

const PORT = Number(process.env.WS_PORT || 4000);
const INTERNAL_TOKEN = (process.env.WS_INTERNAL_TOKEN || "").trim();
const BACKEND_SUMMARY_URL = (
  process.env.BACKEND_PUBLIC_SUMMARY_URL || "http://localhost:8000/api/public/summary"
).trim();
const ALLOWED_ORIGINS = (process.env.CORS_ORIGINS || "http://localhost:3000")
  .split(",")
  .map((o) => o.trim())
  .filter(Boolean);

const app = express();
app.use(cors({ origin: ALLOWED_ORIGINS, credentials: true }));
app.use(express.json({ limit: "64kb" }));

const server = http.createServer(app);
const io = new Server(server, {
  cors: {
    origin: ALLOWED_ORIGINS,
    methods: ["GET", "POST"],
    credentials: true,
  },
});

let onlineCount = 0;
let clientSeq = 0;
let simTick = 0;
const recentMessages = [];
const MAX_HISTORY = 50;

function recordAndBroadcast(sender, message, extra = {}) {
  const entry = { ...formatTimestampMessage(sender, message), ...extra };
  recentMessages.unshift(entry);
  if (recentMessages.length > MAX_HISTORY) {
    recentMessages.pop();
  }
  io.emit("activity:message", entry);
  return entry;
}

async function fetchQueueSummary() {
  try {
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 2000);
    const res = await fetch(BACKEND_SUMMARY_URL, { signal: controller.signal });
    clearTimeout(timer);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    return {
      updated_at: data.updated_at || new Date().toISOString(),
      source: data.source || "database",
      active_queue_count: Number(data.active_queue_count || 0),
      queue_by_status: Array.isArray(data.queue_by_status) ? data.queue_by_status : [],
    };
  } catch {
    simTick += 1;
    return buildSimulationSummary(simTick);
  }
}

app.get("/health", (_req, res) => {
  res.json({
    status: "ok",
    service: "laundryku-websocket",
    onlineCount,
  });
});

// Endpoint internal yang dipanggil FastAPI saat ada perubahan status / pesanan / pembayaran
app.post("/internal/events", (req, res) => {
  const provided = req.header("x-internal-token") || "";
  if (!verifyInternalToken(provided, INTERNAL_TOKEN)) {
    return res.status(401).json({ detail: "Token internal WebSocket tidak valid." });
  }
  const { sender, message, order_code, status } = req.body || {};
  if (!message) {
    return res.status(400).json({ detail: "Field message wajib diisi." });
  }
  const entry = recordAndBroadcast(sender || "Sistem LaundryKu", message, {
    order_code: order_code || null,
    status: status || null,
  });
  return res.status(200).json({ delivered: true, entry });
});

io.on("connection", async (socket) => {
  onlineCount += 1;
  clientSeq += 1;
  const label = `Pengguna-${clientSeq}`;
  socket.data.label = label;

  io.emit("clients:count", { onlineCount });
  socket.emit("activity:history", recentMessages);
  recordAndBroadcast(label, "Terhubung ke halaman monitoring.");

  // Kirim ringkasan awal langsung saat klien baru terhubung
  const initialSummary = await fetchQueueSummary();
  socket.emit("queue:summary", initialSummary);

  socket.on("activity:send", (payload) => {
    const text = String(payload?.message || "").trim();
    if (!text) return;
    recordAndBroadcast(socket.data.label || "Pengguna", text);
  });

  socket.on("disconnect", () => {
    onlineCount = Math.max(0, onlineCount - 1);
    io.emit("clients:count", { onlineCount });
    recordAndBroadcast(socket.data.label || "Pengguna", "Terputus dari monitoring.");
  });
});

// Interval 5 detik mengirim ringkasan status antrean ke seluruh klien aktif
setInterval(async () => {
  if (onlineCount === 0) return;
  const summary = await fetchQueueSummary();
  io.emit("queue:summary", summary);
}, 5000);

server.listen(PORT, () => {
  console.log(`LaundryKu WebSocket Server berjalan di http://localhost:${PORT}`);
});

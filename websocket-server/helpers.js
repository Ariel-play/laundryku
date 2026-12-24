const crypto = require("crypto");

/**
 * Membentuk pesan berformat "[HH:MM:SS] Pengirim: Pesan" sesuai Materi 9.
 */
function formatTimestampMessage(sender, message, date = new Date()) {
  const hh = String(date.getHours()).padStart(2, "0");
  const mm = String(date.getMinutes()).padStart(2, "0");
  const ss = String(date.getSeconds()).padStart(2, "0");
  const safeSender = String(sender || "Sistem").trim().slice(0, 60);
  const safeMessage = String(message || "").trim().slice(0, 300);
  return {
    formatted: `[${hh}:${mm}:${ss}] ${safeSender}: ${safeMessage}`,
    sender: safeSender,
    message: safeMessage,
    timestamp: date.toISOString(),
  };
}

/**
 * Membandingkan token internal menggunakan timingSafeEqual agar tahan timing attack.
 */
function verifyInternalToken(providedToken, expectedToken) {
  if (!expectedToken || !providedToken) return false;
  const a = Buffer.from(String(providedToken));
  const b = Buffer.from(String(expectedToken));
  if (a.length !== b.length) return false;
  return crypto.timingSafeEqual(a, b);
}

/**
 * Menghasilkan ringkasan antrean simulasi jika backend tidak dapat dijangkau.
 */
function buildSimulationSummary(tick = 0) {
  return {
    updated_at: new Date().toISOString(),
    source: "simulasi",
    active_queue_count: 3 + (tick % 4),
    queue_by_status: [
      { status: "DITERIMA", count: 1 + (tick % 2) },
      { status: "DICUCI", count: 1 },
      { status: "DIKERINGKAN", count: tick % 2 },
      { status: "DISETRIKA", count: 1 },
      { status: "SIAP_DIAMBIL", count: (tick + 1) % 2 },
      { status: "SELESAI", count: 4 },
      { status: "DIBATALKAN", count: 0 },
    ],
  };
}

module.exports = {
  formatTimestampMessage,
  verifyInternalToken,
  buildSimulationSummary,
};

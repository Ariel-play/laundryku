import { describe, expect, it } from "vitest";
import helpers from "./helpers.js";

const { formatTimestampMessage, verifyInternalToken, buildSimulationSummary } = helpers;

describe("websocket-server helpers", () => {
  it("memformat pesan bertimestamp sesuai standar [HH:MM:SS] Pengirim: Pesan", () => {
    const fixedDate = new Date("2026-12-24T10:15:30");
    const result = formatTimestampMessage("Pengguna-1", "Data berhasil diperbarui.", fixedDate);
    expect(result.formatted).toBe("[10:15:30] Pengguna-1: Data berhasil diperbarui.");
    expect(result.sender).toBe("Pengguna-1");
  });

  it("memvalidasi token internal dengan timingSafeEqual", () => {
    expect(verifyInternalToken("rahasia-123", "rahasia-123")).toBe(true);
    expect(verifyInternalToken("salah-123", "rahasia-123")).toBe(false);
    expect(verifyInternalToken("", "rahasia-123")).toBe(false);
    expect(verifyInternalToken("rahasia-123", "")).toBe(false);
  });

  it("memberi label simulasi saat backend tidak terjangkau", () => {
    const summary = buildSimulationSummary(2);
    expect(summary.source).toBe("simulasi");
    expect(summary.queue_by_status.length).toBe(7);
  });
});

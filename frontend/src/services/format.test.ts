import { describe, expect, it } from "vitest";
import { formatRupiah, getNextOrderStatus, getStatusBadgeClass } from "./format";

describe("format helpers", () => {
  it("menentukan transisi status cucian berikutnya secara berurutan", () => {
    expect(getNextOrderStatus("DITERIMA")).toBe("DICUCI");
    expect(getNextOrderStatus("DICUCI")).toBe("DIKERINGKAN");
    expect(getNextOrderStatus("DIKERINGKAN")).toBe("DISETRIKA");
    expect(getNextOrderStatus("DISETRIKA")).toBe("SIAP_DIAMBIL");
    expect(getNextOrderStatus("SIAP_DIAMBIL")).toBe("SELESAI");
    expect(getNextOrderStatus("SELESAI")).toBeNull();
    expect(getNextOrderStatus("DIBATALKAN")).toBeNull();
  });

  it("memformat angka menjadi Rupiah Indonesia", () => {
    const formatted = formatRupiah(27000);
    expect(formatted).toContain("27.000");
  });

  it("mengembalikan class warna badge yang berbeda untuk SELESAI dan DIBATALKAN", () => {
    expect(getStatusBadgeClass("SELESAI")).toContain("emerald");
    expect(getStatusBadgeClass("DIBATALKAN")).toContain("rose");
  });
});

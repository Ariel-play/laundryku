# Panduan Uji WebSocket dengan Dua Browser

## Persiapan
1. Pastikan ketiga layanan berjalan:
   - Backend FastAPI: `uvicorn backend.main:app --reload --port 8000`
   - WebSocket Server: `cd websocket-server && npm start` (port `4000`)
   - Frontend Next.js: `cd frontend && npm run dev` (port `3000`)

## Langkah Uji Dua Browser
1. Buka **Browser A** (mis. Chrome normal) di `http://localhost:3000/monitoring`.
   - Verifikasi status koneksi `● Terhubung` dan `Klien Online` bernilai `1`.
2. Buka **Browser B** (mis. Chrome Incognito atau Edge) di `http://localhost:3000/monitoring`.
   - Verifikasi `Klien Online` di **kedua browser** langsung naik menjadi `2`.
3. Kirim pesan dari Browser A, misalnya: `Data berhasil diperbarui.`
   - Verifikasi muncul di kedua browser dengan format `[HH:MM:SS] Pengguna-1: Data berhasil diperbarui.`
4. Amati panel **Ringkasan Antrean Otomatis**: setiap **5 detik** waktu pembaruan terakhir berubah otomatis (jika backend aktif berlabel `database`; jika backend dimatikan berlabel `simulasi`).
5. Di tab lain (login Admin/Kasir), ubah status salah satu pesanan di halaman `/orders/[id]`.
   - Verifikasi pesan perubahan status dari `Sistem LaundryKu` muncul seketika di kedua browser.
6. Tutup Browser B, lalu periksa Browser A: `Klien Online` otomatis turun menjadi `1`.
7. Matikan WebSocket Server lalu ubah status pesanan lagi di `/orders/[id]`.
   - Verifikasi transaksi di database tetap berhasil tanpa error.

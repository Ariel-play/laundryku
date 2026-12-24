# Product Requirements Document (PRD) — LaundryKu

## 1. Nama Aplikasi
**LaundryKu — Sistem Manajemen Laundry Terintegrasi**

## 2. Latar Belakang
Banyak usaha laundry skala kecil dan menengah masih mencatat pesanan menggunakan buku nota manual. Cara ini rentan menimbulkan kesalahan manusia ketika jumlah pelanggan meningkat dan alur kerja cucian berjalan paralel.

## 3. Permasalahan
1. **Pesanan tertukar atau hilang**: identitas pelanggan dan status cucian sulit dilacak tanpa nomor unik.
2. **Perhitungan biaya keliru**: perkalian berat dan tarif per kg dilakukan manual dan rawan salah saat tarif berubah.
3. **Pelanggan tidak mengetahui status cucian**: pelanggan harus menghubungi kasir berulang kali untuk menanyakan apakah cucian sudah selesai.
4. **Laporan pendapatan sulit dibuat**: rekapitulasi harian/bulanan, layanan terlaris, dan status pembayaran membutuhkan waktu lama.
5. **Kurangnya akuntabilitas dan kualitas umpan balik**: perubahan status, aktivitas sistem, dan ulasan pelanggan tidak tercatat atau dievaluasi secara sistematis.

## 4. Tujuan
1. Menyediakan sistem pencatatan pesanan terpusat berbasis database relasional PostgreSQL.
2. Otomatisasi perhitungan total biaya berdasarkan tarif layanan resmi dan berat cucian di backend.
3. Menyediakan pelacakan status cucian secara mandiri oleh pelanggan menggunakan token UUID tanpa login.
4. Menyediakan monitoring antrean real-time bagi staf operasional melalui WebSocket.
5. Mengevaluasi ulasan pelanggan secara otomatis menggunakan AI simulasi (dengan mekanisme retry, backoff, dan fallback).
6. Menyediakan dashboard, audit log, dan laporan pendapatan/layanan yang dapat diekspor ke CSV.

## 5. Target Pengguna & Peran
| Peran | Deskripsi | Hak Akses Utama |
|---|---|---|
| **Admin** | Pemilik atau pengelola laundry | Kelola user, layanan, pelanggan, pesanan, pembayaran, laporan, ekspor CSV, audit log, simulasi kegagalan (dev/admin), monitoring |
| **Kasir** | Staf operasional harian | Lihat layanan, kelola pelanggan, buat & kelola pesanan, ubah status cucian, catat pembayaran, lihat dashboard & monitoring |
| **Pelanggan** | Konsumen laundry (tanpa login) | Cek status cucian menggunakan `tracking_token` UUID, melihat riwayat status, mengirim ulasan setelah status `SELESAI`, melihat katalog publik (`/csr`, `/ssr`) |

## 6. Alasan Pemilihan Database PostgreSQL
- **Relasi kuat (Referential Integrity)**: foreign key antar tabel `customers`, `orders`, `order_items`, `payments`, `order_status_history`, `reviews`, `ai_evaluations`.
- **Transaksi ACID**: memastikan pembuatan pesanan, item, riwayat status, dan pembayaran tidak pernah tersimpan setengah jadi.
- **Constraint ketat**: mendukung `UNIQUE`, `CHECK`, dan tipe `NUMERIC(12,2)` untuk presisi uang (menghindari galat floating-point).
- **Standar produksi**: sangat cocok untuk aplikasi transaksional dan mudah dijalankan baik lokal maupun di cloud (Railway/CI GitHub Actions).

## 7. Functional Requirements (FR)
- **FR-01 Dashboard**: menampilkan jumlah pesanan hari ini, ringkasan pesanan per status, total pendapatan, total pelanggan, dan grafik ringkas.
- **FR-02 Authentication & Authorization**: login, logout, manajemen user (khusus Admin), password di-hash dengan bcrypt, autentikasi JWT, otorisasi berbasis peran (RBAC).
- **FR-03 CRUD Lengkap**: operasi Create, Read, Update, Delete (beserta pencarian, filter, dan pagination) untuk user, pelanggan, layanan, pesanan, dan pembayaran.
- **FR-04 Detail Data**: halaman detail pesanan (item, pembayaran, riwayat status, ulasan, evaluasi AI) dan detail pelanggan (profil + riwayat pesanan).
- **FR-05 Database Permanen**: seluruh data inti tersimpan di PostgreSQL melalui SQLAlchemy 2 dan dikelola dengan migration Alembic.
- **FR-06 Audit Log**: pencatatan otomatis setiap request dan aktivitas penting ke memori (`MemoryLogTracker`) dan tabel `audit_logs`, menampilkan total request, frekuensi per status (200, 404, 500), daftar endpoint per status, jumlah IP unik, dan riwayat aktivitas.
- **FR-07 REST API & Validasi**: API terdokumentasi di Swagger/OpenAPI dengan validasi ketat Pydantic (201 untuk create, 200 untuk read, 400/409 untuk aturan bisnis/duplikat, 404 tidak ditemukan, 422 validasi, 500 tanpa bocoran detail sensitif).
- **FR-08 Aturan Bisnis Cucian**: nama >= 3 karakter; nomor HP 10–13 digit angka unik; berat 0,5–50 kg; harga dihitung backend; urutan status `DITERIMA → DICUCI → DIKERINGKAN → DISETRIKA → SIAP_DIAMBIL → SELESAI`; batal hanya saat `DITERIMA`; `SELESAI` hanya jika lunas; bayar minimal sebesar total dan tidak boleh ganda; ulasan sekali hanya saat `SELESAI`.
- **FR-09 AI Evaluator**: mengevaluasi ulasan pelanggan menjadi `grade` (A/B/C/D), `similarity_score` (0.0–1.0), dan `notes`, tervalidasi Pydantic, mendukung pergantian implementasi (`MockAIEvaluator` dan `RuleBasedEvaluator`).
- **FR-10 Retry & Fallback**: layanan AI evaluator dan notifikasi menjalankan 1 percobaan awal + maksimal 3 retry (jeda 1, 2, 4 detik) khusus error sementara; jika gagal, beralih ke fallback lokal dengan penanda `source: "fallback"` dan mencatat log JSON per baris di `logs/`.
- **FR-11 Real-Time Monitoring**: server Node.js + Socket.IO mengirim pesan bertimestamp, menghitung jumlah klien aktif, mengirim ringkasan antrean tiap 5 detik, dan menerima notifikasi perubahan status dari FastAPI. Transaksi utama tetap sukses walau server WebSocket mati.
- **FR-12 CSR & SSR**: halaman `/csr` (pengambilan data di browser) dan `/ssr` (pengambilan data di server tanpa cache) menampilkan informasi publik layanan dan ringkasan antrean memakai komponen tampilan yang sama.
- **FR-13 Laporan & Ekspor CSV**: pendapatan per periode, layanan terlaris, ringkasan status, serta ekspor data ke format CSV.

## 8. Non-Functional Requirements (NFR)
- **NFR-01 Keamanan**: validasi input backend, hashing bcrypt, JWT, RBAC, parameterized ORM query, CORS terbatas, rahasia di `.env`, sanitasi log (tidak ada password/JWT/tracking token), pesan error aman.
- **NFR-02 Keandalan**: transaksi database atomik, retry + exponential backoff + fallback, tidak ada unhandled exception yang menjatuhkan server.
- **NFR-03 Keterpeliharaan**: arsitektur berlapis (Presentation, Business Logic, Data Access), penerapan prinsip SOLID, kode sederhana dengan komentar berbahasa Indonesia.
- **NFR-04 Keterujian**: test otomatis backend (Pytest + PostgreSQL test DB) dan frontend/websocket (Vitest), linting (Ruff & ESLint), pipeline CI GitHub Actions.
- **NFR-05 Responsivitas & Bahasa**: UI responsif (desktop & mobile) memakai Tailwind CSS dan seluruhnya berbahasa Indonesia.
- **NFR-06 Performa**: dapat diukur secara nyata lewat Lighthouse pada production build (`npm run build && npm start`) untuk membandingkan `/csr` dan `/ssr`.

## 9. Ruang Lingkup & Batasan
- **Termasuk**: manajemen operasional internal (Admin, Kasir), pelacakan token UUID publik, ulasan pelanggan, evaluasi AI simulasi, notifikasi mock (WhatsApp & Email), monitoring real-time Socket.IO, laporan CSV, dokumentasi, pengujian otomatis, panduan deployment.
- **Tidak termasuk (batasan)**: integrasi payment gateway uang asli, pengiriman pesan WhatsApp/SMTP sungguhan, model LLM eksternal berbayar (digantikan AI simulasi/rule-based yang deterministik dan bisa diuji offline), aplikasi mobile native, manajemen multi-cabang.

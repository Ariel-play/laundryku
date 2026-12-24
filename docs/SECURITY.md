# Dokumentasi Keamanan (SECURITY.md)

Dokumen ini merinci risiko keamanan utama pada aplikasi **LaundryKu** serta mitigasi yang benar-benar telah diterapkan pada kode sumber.

| No | Risiko Keamanan | Dampak | Mitigasi yang Diterapkan | Bukti File |
|---|---|---|---|---|
| 1 | **Brute Force Login** | Penyerang menebak password staf secara berulang. | Hash password memakai **bcrypt** dengan salt acak + **LoginRateLimiter** memblokir sementara setelah 5 kegagalan dalam 5 menit (`HTTP 429`). | `backend/api/security.py`, `backend/business_logic/service.py` |
| 2 | **Akses Tanpa Hak & IDOR** | Kasir atau pihak luar memodifikasi layanan, laporan, user, atau audit log. | Autentikasi **JWT** (Bearer/cookie `HttpOnly; SameSite=Lax`) dan dependency RBAC `require_roles("ADMIN")` / `require_roles("ADMIN", "KASIR")` di setiap endpoint privat. Akses pelanggan tanpa login hanya boleh melalui `tracking_token` UUID acak (bukan integer berurutan). | `backend/api/security.py`, `backend/presentation/routes.py` |
| 3 | **SQL Injection** | Manipulasi query database lewat kolom pencarian atau input ID. | Seluruh akses data memakai **SQLAlchemy 2 ORM** dan query berparameter (`select()`, `.where()`, `.ilike()`), tanpa penggabungan string SQL mentah. | `backend/data_access/repository.py` |
| 4 | **XSS pada Ulasan & Input Pengguna** | Skrip berbahaya dijalankan di browser staf/pelanggan saat menampilkan komentar ulasan. | React/Next.js melakukan HTML escaping otomatis pada seluruh teks JSX (tidak ada penggunaan `dangerouslySetInnerHTML`), ditambah validasi panjang & skema Pydantic di backend. | `frontend/src/app/track/page.tsx`, `frontend/src/app/orders/[id]/page.tsx`, `backend/schemas/dto.py` |
| 5 | **Kebocoran Rahasia, Token & Error Sensitif** | Token pelacakan UUID, password, JWT, atau stack trace bocor di log/respons. | `.env` diabaikan Git (`.gitignore`), `backend/check_env.py` tidak mencetak nilai `SECRET_TOKEN`, `redact_endpoint()` menyamarkan UUID menjadi `[REDACTED]` sebelum masuk `MemoryLogTracker` dan `audit_logs`, endpoint internal WebSocket diverifikasi dengan `crypto.timingSafeEqual`, dan global exception handler mengembalikan pesan umum tanpa stack trace. | `.gitignore`, `backend/audit_log/tracker.py`, `backend/presentation/handlers.py`, `websocket-server/helpers.js` |
| 6 | **CSV Formula Injection** | Ekspor CSV berisi sel berawalan `=`, `+`, `-`, `@` dieksekusi oleh spreadsheet. | `CsvDataExporter.export_csv()` menambahkan prefix tanda petik tunggal `'` pada sel berpotensi berbahaya. | `backend/solid/reports.py` |

## Pembatasan CORS & Environment
- CORS dibatasi hanya ke daftar `CORS_ORIGINS` dari `.env` (default `http://localhost:3000`).
- Endpoint `/api/dev/trigger-500` dan `PATCH /api/admin/simulations` hanya aktif pada mode development/test (`APP_ENV`).

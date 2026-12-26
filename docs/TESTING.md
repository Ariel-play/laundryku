# Laporan Pengujian (TESTING.md)

Catatan hasil pengujian jujur per skenario. Item yang membutuhkan tindakan manual/kredensial/instalasi paket eksternal ditandai secara eksplisit sebagai **BELUM DIUJI**.

| No | Modul / Skenario | Hasil Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| 1 | `backend/check_env.py` membaca `SECRET_TOKEN` | Terbaca tanpa mencetak nilai token | `STATUS: SECRET_TOKEN terbaca (panjang: 48 karakter, nilai disembunyikan).` | LULUS |
| 2 | Audit Log (`LogEntry` immutable, `Counter`, `defaultdict`, `set`, sanitasi UUID, 200/404/500) | 4/4 test Pytest lulus | 4 test audit log lulus dalam pytest penuh di Windows (23 passed) | LULUS |
| 3 | SOLID Demo (`python -m backend.solid.demo`) | OCP/LSP, ISP, DIP, SRP berjalan tanpa error | Seluruh output `[OCP/LSP]`, `[ISP]`, `[DIP]`, `[SRP]` berhasil tanpa `isinstance()` | LULUS |
| 4 | SOLID Unit Tests (`pytest backend/tests/test_solid.py`) | 4/4 test lulus | `4 passed in 0.13s` | LULUS |
| 5 | AI Evaluator & Retry/Fallback (`pytest backend/tests/test_ai_and_retry.py`) | 7/7 test lulus (termasuk 4 skenario retry 1-2-4s, fallback, log JSONL, validation no-retry) | `7 passed in 0.68s` | LULUS |
| 6 | Alembic DDL SQL offline (`python -m alembic upgrade head --sql`) | Menghasilkan DDL PostgreSQL valid untuk 10 tabel | Exit code 0; seluruh 10 tabel, FK, UNIQUE, CHECK, dan INDEX terbuat rapi | LULUS |
| 7 | WebSocket helpers (`node --check` & uji `formatTimestampMessage`, `verifyInternalToken`, `buildSimulationSummary`) | Sintaks valid, format `[10:15:30] Pengguna-1: ...`, verifikasi token benar | Exit code 0; output sesuai ekspektasi | LULUS |
| 8 | Alembic `upgrade head` live & `seed.py` di PostgreSQL 18 | 10 tabel terbuat di `laundryku_db` dan data demo terisi | Migration 0001 berhasil; seed: 2 user, 5 layanan, 6 pelanggan, 6 pesanan (laptop Windows) | LULUS |
| 9 | Database Pytest (`test_database.py`) di `laundryku_test_db` | CRUD, FK, UNIQUE, CHECK, not-found lulus | test_database.py 5 test lulus di Windows | LULUS |
| 10 | REST API Pytest (`test_api.py` + `test_audit_log.py` versi auth) | 201/200/401/403/409/422 lulus | test_api.py 3 test dan test_audit_log.py 4 test lulus di Windows | LULUS |
| 11 | Ruff linter (`ruff check backend`) | 0 error lint | 20 temuan diperbaiki; 0 error tersisa (Windows) | LULUS |
| 12 | Frontend Vitest, ESLint, Typecheck, `npm run build` | Semua lulus tanpa error | Vitest 3 lulus; ESLint src, typecheck, dan build lulus (lingkungan Linux terpisah); build Vercel berhasil | LULUS |
| 13 | WebSocket Vitest (`npm test`) | 3/3 test lulus | 3 test lulus (lingkungan Linux terpisah) | LULUS |
| 14 | Uji 2 Browser `/monitoring` | Klien online 1→2→1, pesan real-time, interval 5 dtk | Mengikuti `docs/WEBSOCKET_TEST_GUIDE.md` | BELUM DIUJI |
| 15 | Lighthouse `/csr` vs `/ssr` | FCP, LCP, Performance Score nyata | Mengikuti `docs/LIGHTHOUSE.md` (angka tidak dikarang) | BELUM DIUJI |
| 16 | GitHub Actions CI | Semua job hijau saat push ke GitHub | Menunggu remote GitHub & `git push` | BELUM DIUJI |

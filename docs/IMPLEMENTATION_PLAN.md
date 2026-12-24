# Rencana Implementasi — LaundryKu

Dokumen ini merinci rencana kerja berurutan dari Fase 1 hingga Fase 12 sesuai urutan proyek.

| Fase | Judul | Output Utama | Branch Git | Status |
|---|---|---|---|---|
| 1 | Rencana, PRD, ERD, diagram | `IMPLEMENTATION_PLAN.md`, `DECISIONS.md`, `PRD.md`, `UseCaseDiagram.mmd`, `ClassDiagram.mmd` + `.png`, `ERD.mmd` + `.png` | (sebelum git init) | Selesai |
| 2 | Setup proyek, Git, environment | Struktur folder lengkap, `.gitignore`, `.env.example`, `.env`, skrip baca `SECRET_TOKEN`, `docker-compose.yml`, commit awal `main` | `main` | Selesai |
| 3 | Audit log | `LogEntry` (`namedtuple`), `ILogTracker`, `MemoryLogTracker`, middleware FastAPI, endpoint audit log, merge `--no-ff`, tag `v1.0.0` | `feat/audit-log` → `main` | Selesai |
| 4 | Database, model, migration | 10 tabel PostgreSQL, SQLAlchemy 2 models, Alembic migrations, seed data, test CRUD & FK | `feat/database` → `main` | Kode Selesai (DB live menunggu `.env`) |
| 5 | Layered architecture, SOLID, auth | `presentation/`, `business_logic/`, `data_access/`, `solid/` + `demo.py`, bcrypt + JWT + RBAC | `feat/authentication` → `main` | Selesai (uji bcrypt menunggu install) |
| 6 | REST API dan CRUD | Endpoint CRUD lengkap + validasi Pydantic + Swagger + pagination/filter/search + laporan & ekspor CSV | `feat/api` → `main` | Kode Selesai (uji live menunggu DB & `bcrypt`) |
| 7 | AI Evaluator, retry, fallback | `GradingSummary`, `IAIEvaluator`, `MockAIEvaluator`, `RuleBasedEvaluator`, retry 1/2/4 dtk + fallback + log JSONL di `logs/` | `feat/ai-evaluator` → `main` | Selesai (7/7 test lulus) |
| 8 | Frontend, dashboard, laporan | Next.js App Router + Tailwind CSS: landing, login, track, dashboard, customers, services, orders, payments, reports, audit-logs, users | `feat/frontend` → `main` | Kode Selesai (`npm install` & build menunggu) |
| 9 | WebSocket dan monitoring | Server Node.js + Express + Socket.IO, endpoint internal bertoken, interval 5 detik, halaman `/monitoring`, panduan uji 2 browser | `feat/websocket` → `main` | Kode Selesai (helper lolos; uji 2 browser menunggu) |
| 10 | CSR dan SSR | `/csr` dan `/ssr` dengan komponen bersama, `docs/LIGHTHOUSE.md` (template angka kosong menunggu pengujian nyata) | `feat/csr-ssr` → `main` | Kode Selesai (Lighthouse menunggu uji manual) |
| 11 | Testing dan CI | Suite Pytest (PostgreSQL test DB) + Vitest (frontend & websocket), Ruff, ESLint, `.github/workflows/ci.yml` | `feat/testing-ci` → `main` | Kode Selesai (CI menunggu push GitHub) |
| 12 | Dokumentasi, checklist, deployment | `README.md`, `API-Documentation.md`, `TESTING.md`, `SECURITY.md`, `GIT_EVIDENCE.md`, `ORAL_DEFENSE.md`, `CHECKLIST.md`, panduan deploy Vercel/Railway | `feat/docs-deploy` → `main` | Selesai |

## Checklist Pemeriksaan Tiap Akhir Fase
- Jalankan aplikasi/modul terkait dan test relevan.
- Perbaiki semua error sebelum commit.
- Pastikan tidak ada rahasia (`.env`, password, token) ikut ter-commit.
- Merge branch fitur ke `main` dengan `git merge --no-ff` tanpa menghapus branch.
- Laporkan ringkasan jujur (apa yang sudah diuji dan yang belum diuji).

## Catatan Ketersediaan Soal
- Pemeriksaan workspace `d:\Tubes pemlan` pada awal pengerjaan menunjukkan file `SOAL_FP_PEMLAN.pdf` tidak ditemukan, sehingga spesifikasi mengikuti seluruh instruksi prompt pengguna.

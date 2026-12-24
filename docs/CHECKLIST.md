# Checklist Definisi Selesai (CHECKLIST.md)

Status jujur setiap ketentuan Bagian 4–12 beserta file bukti.

| Kategori | Ketentuan | File Bukti | Status |
|---|---|---|---|
| Fitur 1 | Dashboard (hari ini, status, pendapatan, pelanggan, grafik) | `frontend/src/app/dashboard/page.tsx`, `backend/presentation/routes.py` | LULUS (kode siap; uji live menunggu DB/npm) |
| Fitur 2 | Authentication (bcrypt, JWT, logout, RBAC) | `backend/api/security.py`, `frontend/src/app/login/page.tsx` | PERLU TINDAKAN SAYA (install `bcrypt` & uji live) |
| Fitur 3 | CRUD user, pelanggan, layanan, pesanan, pembayaran (+ search/filter/pagination) | `backend/presentation/routes.py`, `frontend/src/app/{users,customers,services,orders,payments}/page.tsx` | LULUS (kode siap; uji live menunggu DB/npm) |
| Fitur 4 | Detail pesanan & detail pelanggan | `frontend/src/app/orders/[id]/page.tsx`, `frontend/src/app/customers/[id]/page.tsx` | LULUS (kode siap) |
| Fitur 5 | Database permanen PostgreSQL (10 tabel, Alembic, seed) | `backend/models/entities.py`, `database/migrations/versions/0001_initial_schema.py`, `backend/data_access/seed.py` | PERLU TINDAKAN SAYA (isi password PG di `.env`) |
| Fitur 6 | Audit Log | `backend/audit_log/{tracker.py,middleware.py}`, `frontend/src/app/audit-logs/page.tsx` | LULUS (unit inti lulus) |
| Fitur 7 | REST API + Pydantic + Swagger | `backend/schemas/dto.py`, `backend/presentation/routes.py` | LULUS (uji live menunggu DB/bcrypt) |
| Fitur 8 | AI Evaluator (`GradingSummary`, `MockAIEvaluator`, `RuleBasedEvaluator`) | `backend/ai_evaluator/{evaluator.py,service.py}`, `backend/tests/test_ai_and_retry.py` | LULUS |
| Fitur 9 | Retry & Fallback (1+3 retry, jeda 1-2-4s, JSONL log, `source: fallback`) | `backend/retry_fallback/runner.py`, `backend/tests/test_ai_and_retry.py` | LULUS |
| Fitur 10 | Real-Time Monitoring (Socket.IO, interval 5s, endpoint internal bertoken) | `websocket-server/{server.js,helpers.js}`, `frontend/src/app/monitoring/page.tsx` | LULUS (helper lolos; uji 2 browser BELUM) |
| Fitur 11 | CSR & SSR + Panduan Lighthouse | `frontend/src/app/{csr,ssr}/page.tsx`, `docs/LIGHTHOUSE.md` | PERLU TINDAKAN SAYA (pengukuran Lighthouse Chrome) |
| Fitur 12 | Laporan & Ekspor CSV | `backend/solid/reports.py`, `frontend/src/app/reports/page.tsx` | LULUS (kode siap; uji live menunggu DB/npm) |
| Materi 1 | namedtuple, Counter, defaultdict, set, ILogTracker | `backend/audit_log/tracker.py` | LULUS |
| Materi 2 | 5 Prinsip SOLID + `demo.py` + test + dipakai aplikasi nyata | `backend/solid/*.py`, `backend/tests/test_solid.py` | LULUS |
| Materi 3 | Git flow, `.gitignore`, `.env.example`, `check_env.py`, `--no-ff`, tag `v1.0.0` | Git repo, `docs/GIT_EVIDENCE.md`, `backend/check_env.py` | LULUS (push GitHub & screenshot menunggu user) |
| Materi 4 | Layered architecture & custom exceptions | `backend/{presentation,business_logic,data_access}/` | LULUS |
| Materi 5 | 10 tabel PostgreSQL, constraint, FK, migration, test DB | `backend/models/entities.py`, `backend/tests/test_database.py` | PERLU TINDAKAN SAYA (uji live PG test DB) |
| Materi 6 | REST API Pydantic 201/200/409/422 + Swagger | `backend/schemas/dto.py`, `backend/tests/test_api.py` | PERLU TINDAKAN SAYA (uji live) |
| Materi 7 | AI Evaluator tervalidasi Pydantic & DIP | `backend/ai_evaluator/*.py`, `backend/tests/test_ai_and_retry.py` | LULUS |
| Materi 8 | Retry 1-2-4s + fallback + JSONL + 4 skenario test | `backend/retry_fallback/runner.py`, `backend/tests/test_ai_and_retry.py` | LULUS |
| Materi 9 | WebSocket Socket.IO + panduan 2 browser | `websocket-server/`, `docs/WEBSOCKET_TEST_GUIDE.md` | BELUM (uji 2 browser menunggu run server) |
| Materi 10 | CSR vs SSR + Lighthouse | `frontend/src/app/{csr,ssr}/page.tsx`, `docs/LIGHTHOUSE.md` | PERLU TINDAKAN SAYA (uji Lighthouse manual) |
| Keamanan | `docs/SECURITY.md` + mitigasi nyata | `docs/SECURITY.md`, `backend/api/security.py`, `backend/solid/reports.py` | LULUS |
| Dokumentasi | PRD, UseCase, ClassDiagram, ERD (`.mmd` + `.png`), API, TESTING, ORAL_DEFENSE, README | `docs/`, `README.md` | LULUS |
| Testing | Pytest & Vitest | `backend/tests/`, `frontend/src/services/format.test.ts`, `websocket-server/server.test.js` | PERLU TINDAKAN SAYA (install paket & DB) |
| CI/CD | `.github/workflows/ci.yml` | `.github/workflows/ci.yml` | PERLU TINDAKAN SAYA (push GitHub & screenshot) |
| Deployment | Panduan Vercel + Railway | `docs/DEPLOYMENT.md` | PERLU TINDAKAN SAYA (akun hosting) |

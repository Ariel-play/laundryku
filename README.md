# LaundryKu — Sistem Manajemen Laundry Terintegrasi

Aplikasi web full-stack untuk menggantikan pencatatan laundry manual dengan sistem terintegrasi: perhitungan biaya otomatis di backend, pelacakan status cucian melalui token UUID tanpa login, monitoring antrean real-time via Socket.IO, evaluasi ulasan otomatis berbasis AI simulasi (retry, exponential backoff, fallback), audit log, dashboard, dan laporan ekspor CSV.

## Fitur Utama (12/12)
1. **Dashboard** operasional (pesanan hari ini, status, pendapatan, pelanggan, grafik 7 hari).
2. **Authentication & RBAC** (Admin & Kasir, hash bcrypt, JWT, cookie HttpOnly).
3. **CRUD Lengkap** (user, pelanggan, layanan, pesanan, pembayaran + pencarian, filter, pagination).
4. **Detail Data** (detail pesanan lengkap + detail pelanggan dan riwayat transaksinya).
5. **Database Permanen** PostgreSQL (10 tabel relasional, constraint, index, Alembic migration).
6. **Audit Log** (`MemoryLogTracker` + tabel `audit_logs`, sanitasi token UUID).
7. **REST API** terdokumentasi di Swagger (`http://localhost:8000/docs`).
8. **AI Evaluator** (`MockAIEvaluator` & `RuleBasedEvaluator`, tervalidasi Pydantic `GradingSummary`).
9. **Retry & Fallback** (1 percobaan awal + 3 retry jeda 1/2/4 detik, fallback lokal, log JSONL).
10. **Real-Time Monitoring** (Node.js + Express + Socket.IO, interval 5 detik, notifikasi perubahan status).
11. **CSR & SSR** (`/csr` dan `/ssr` berbagi komponen `PublicServiceCatalog` tanpa data pribadi).
12. **Laporan & Ekspor CSV** (pendapatan per periode, layanan terlaris, ringkasan status).

## Mengapa PostgreSQL?
PostgreSQL mendukung relasi foreign key yang ketat, transaksi ACID agar pencatatan pesanan + item + pembayaran bersifat atomik, tipe `NUMERIC(12,2)` untuk presisi uang, serta `UNIQUE` dan `CHECK` constraint langsung di level database.

## Struktur Proyek
```text
laundryku/
├── frontend/src/{app,components,services,styles}
├── backend/
│   ├── presentation/{routes.py,handlers.py}
│   ├── business_logic/{service.py,exceptions.py}
│   ├── data_access/{database.py,repository.py,seed.py}
│   ├── models/  schemas/  api/  audit_log/
│   ├── ai_evaluator/  retry_fallback/  solid/  tests/
│   ├── check_env.py  main.py  requirements.txt
├── websocket-server/{server.js,helpers.js,server.test.js,package.json}
├── database/{migrations/,init-test-db.sql}
├── docs/
├── logs/
├── .github/workflows/ci.yml
├── alembic.ini  pyproject.toml  docker-compose.yml  .env.example  .gitignore
```

## Pemetaan 10 Materi Praktikum ke Kode
| Materi | Topik | Lokasi File |
|---|---|---|
| 1 | Immutable Data Structure & Audit Log | `backend/audit_log/tracker.py`, `backend/audit_log/middleware.py` |
| 2 | SOLID (SRP, OCP, LSP, ISP, DIP) | `backend/solid/{payment_methods,reports,notifiers,order_processor,demo}.py` |
| 3 | Git & Environment | `.gitignore`, `.env.example`, `backend/check_env.py`, `docs/GIT_EVIDENCE.md` |
| 4 | Layered Architecture & Error Handling | `backend/presentation/`, `backend/business_logic/`, `backend/data_access/` |
| 5 | Database PostgreSQL & Alembic | `backend/models/entities.py`, `database/migrations/versions/0001_initial_schema.py`, `backend/data_access/seed.py` |
| 6 | REST API & Pydantic | `backend/schemas/dto.py`, `backend/presentation/routes.py` |
| 7 | AI Evaluator | `backend/ai_evaluator/{evaluator.py,service.py}` |
| 8 | Retry, Backoff & Fallback | `backend/retry_fallback/runner.py`, `logs/retry_fallback.jsonl` |
| 9 | WebSocket & Monitoring | `websocket-server/server.js`, `frontend/src/app/monitoring/page.tsx` |
| 10 | CSR, SSR & Lighthouse | `frontend/src/app/{csr,ssr}/page.tsx`, `frontend/src/components/PublicServiceCatalog.tsx`, `docs/LIGHTHOUSE.md` |

## Cara Instalasi & Menjalankan Lokal
1. **Salin dan isi `.env`** (isi password PostgreSQL lokal pada `DATABASE_URL` dan `TEST_DATABASE_URL`):
   ```bash
   cp .env.example .env
   ```
   *(Opsional jika memakai Docker: `docker compose up -d`)*
2. **Backend (Python 3.12+)**:
   ```bash
   python -m venv .venv
   # Windows PowerShell: .\.venv\Scripts\Activate.ps1
   pip install -r backend/requirements.txt
   python backend/check_env.py
   alembic upgrade head
   python -m backend.data_access.seed
   uvicorn backend.main:app --reload --port 8000
   ```
3. **WebSocket Server (Node.js 20+)**:
   ```bash
   cd websocket-server
   npm install
   npm start
   ```
4. **Frontend (Next.js)**:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## Akun Demo (dibuat oleh `seed.py`)
| Peran | Username | Password |
|---|---|---|
| Admin | `admin` | `Admin123!` |
| Kasir | `kasir` | `Kasir123!` |
| Pelanggan (tanpa login) | Token contoh: `11111111-1111-4111-8111-111111111111` | buka `/track` |

## Dokumentasi Lengkap
- [PRD](docs/PRD.md) • [Keputusan Teknis](docs/DECISIONS.md) • [API Documentation](docs/API-Documentation.md)
- Diagram: [ERD](docs/ERD.png) • [Class Diagram](docs/ClassDiagram.png) • [Use Case](docs/UseCaseDiagram.png)
- [Keamanan](docs/SECURITY.md) • [Pengujian](docs/TESTING.md) • [Bukti Git](docs/GIT_EVIDENCE.md)
- [Uji WebSocket](docs/WEBSOCKET_TEST_GUIDE.md) • [Lighthouse CSR/SSR](docs/LIGHTHOUSE.md)
- [Oral Code Defense](docs/ORAL_DEFENSE.md) • [Deployment](docs/DEPLOYMENT.md) • [Checklist](docs/CHECKLIST.md)

# LaundryKu — Sistem Manajemen Laundry Terintegrasi

Aplikasi manajemen laundry full-stack untuk mengatasi pencatatan manual, kesalahan perhitungan biaya, pelacakan status cucian pelanggan, monitoring antrean real-time, serta evaluasi ulasan otomatis berbasis AI simulasi.

> Status: Dalam tahap pengembangan berurutan (Fase 2 — Setup Proyek, Git, dan Environment). Dokumentasi lengkap akan diperbarui pada Fase 12.

## Struktur Proyek
- `frontend/` — Next.js (App Router), TypeScript, Tailwind CSS
- `backend/` — FastAPI, Pydantic, SQLAlchemy 2, Alembic, Pytest, Ruff
- `websocket-server/` — Node.js, Express, Socket.IO
- `database/migrations/` — Migration Alembic untuk PostgreSQL
- `docs/` — PRD, ERD, Class Diagram, Use Case Diagram, keputusan teknis
- `logs/` — Log JSONL retry & fallback runtime
- `.github/workflows/ci.yml` — Pipeline CI (akan ditambahkan pada Fase 11)

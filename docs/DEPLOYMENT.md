# Panduan Deployment (DEPLOYMENT.md)

Arsitektur produksi yang direkomendasikan:
- **Frontend (Next.js)**: Vercel
- **Backend (FastAPI), PostgreSQL, dan WebSocket Server (Node.js + Socket.IO)**: Railway

## 1. Deploy PostgreSQL di Railway
1. Buat project baru di Railway → tambahkan layanan **PostgreSQL**.
2. Catat connection string (`DATABASE_URL`), lalu ubah awalan `postgresql://` menjadi `postgresql+psycopg2://` jika diperlukan.

## 2. Deploy Backend FastAPI di Railway
1. Tambahkan service baru dari repositori GitHub ini.
2. Root directory: `/` (root repositori, karena `alembic.ini` dan `database/migrations/` berada di root).
3. Build command: `pip install -r backend/requirements.txt`
4. Start command: `alembic upgrade head && uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
5. Atur Environment Variables:
   - `APP_ENV=production`
   - `DATABASE_URL=postgresql+psycopg2://...`
   - `SECRET_TOKEN=<string-acak-48-karakter>`
   - `JWT_SECRET_KEY=<string-acak-48-karakter>`
   - `JWT_ALGORITHM=HS256`
   - `JWT_EXPIRE_MINUTES=120`
   - `CORS_ORIGINS=https://<domain-frontend>.vercel.app`
   - `WS_SERVER_URL=https://<domain-ws>.up.railway.app`
   - `WS_INTERNAL_TOKEN=<string-acak-sama-dengan-ws>`
   - `AI_SIMULATE_FAILURE=false`
   - `NOTIFIER_SIMULATE_FAILURE=false`
6. *(Opsional)* Jalankan seed demo sekali melalui Railway CLI: `python -m backend.data_access.seed`.

## 3. Deploy WebSocket Server di Railway
1. Tambahkan service baru dari repositori GitHub yang sama.
2. Root directory: `websocket-server`
3. Build command: `npm install`
4. Start command: `npm start`
5. Environment Variables:
   - `WS_PORT=$PORT`
   - `WS_INTERNAL_TOKEN=<string-acak-sama-dengan-backend>`
   - `CORS_ORIGINS=https://<domain-frontend>.vercel.app`
   - `BACKEND_PUBLIC_SUMMARY_URL=https://<domain-backend>.up.railway.app/api/public/summary`

## 4. Deploy Frontend Next.js di Vercel
1. Import repositori GitHub ke Vercel.
2. Root directory: `frontend`
3. Framework preset: **Next.js**
4. Environment Variables:
   - `NEXT_PUBLIC_API_URL=https://<domain-backend>.up.railway.app`
   - `NEXT_PUBLIC_WS_URL=https://<domain-ws>.up.railway.app`
   - `BACKEND_INTERNAL_URL=https://<domain-backend>.up.railway.app`
5. Deploy dan verifikasi halaman `/`, `/track`, `/csr`, `/ssr`, `/monitoring`, dan `/login`.
6. **Catatan Cookie Lintas Domain**: bila frontend dan backend memakai domain berbeda di produksi, arahkan `NEXT_PUBLIC_API_URL` ke `""` (kosong) dan ubah path API browser ke `/backend-api` sehingga rewrite Next.js (`frontend/next.config.ts`) menjaga cookie `HttpOnly` tetap *same-origin*.

## 5. Menjalankan Secara Lokal (Alternatif Demo)
Jika belum memakai hosting cloud, seluruh layanan berjalan mulus secara lokal:
- Terminal 1 (Backend): `uvicorn backend.main:app --reload --port 8000`
- Terminal 2 (WebSocket): `cd websocket-server && npm start`
- Terminal 3 (Frontend): `cd frontend && npm run dev`

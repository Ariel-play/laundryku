# Persiapan Oral Code Defense (ORAL_DEFENSE.md)

Jawaban singkat dan mudah dijelaskan beserta rujukan file dan baris kode asli pada proyek **LaundryKu**.

## 12 Pertanyaan Utama

### 1. Mengapa memakai `namedtuple`, `Counter`, `defaultdict`, dan `set`?
- **`namedtuple`** (`backend/audit_log/tracker.py:10`): `LogEntry = namedtuple("LogEntry", ["ip_address", "endpoint", "status_code"])` bersifat *immutable* sehingga histori log tidak bisa diubah tanpa sengaja setelah tercatat.
- **`Counter`** (`backend/audit_log/tracker.py:42`): menghitung frekuensi kode status HTTP (200, 404, 500, dst.) secara cepat dan bersih.
- **`defaultdict(list)`** (`backend/audit_log/tracker.py:44`): otomatis membuat list baru saat kode status baru muncul untuk menyimpan daftar endpoint per status tanpa `if key not in dict`.
- **`set`** (`backend/audit_log/tracker.py:46`): menyimpan alamat IP unik secara otomatis tanpa duplikasi (`O(1)` lookup).

### 2. Bagaimana penerapan lima prinsip SOLID?
- **SRP**: `OrderProcessor` (`backend/solid/order_processor.py:18`) mengurusi logika pesanan; `ReportGenerator` (`backend/solid/reports.py:38`) menyusun laporan; `LaundryRepository` (`backend/data_access/repository.py`) khusus akses database.
- **OCP**: `PaymentMethod` (`backend/solid/payment_methods.py:22`) diperluas dengan `CashPayment` (`:43`), `TransferPayment` (`:67`), dan `DigitalWalletPayment` (`:91`) tanpa mengubah `OrderProcessor`.
- **LSP**: semua turunan `PaymentMethod` mengembalikan `PaymentResult` dan dipanggil seragam lewat `handler.process(...)` di `OrderProcessor.process_payment` (`backend/solid/order_processor.py:125`) tanpa `isinstance()`.
- **ISP**: `IReportGenerator` (`backend/solid/reports.py:12`) dipisah dari `IDataExporter` (`:30`) sehingga `ReportGenerator` dan `CsvDataExporter` (`:75`) hanya mengimplementasikan kontrak yang dibutuhkan.
- **DIP**: `OrderProcessor` menerima `INotifier` (`backend/solid/notifiers.py:8`) lewat constructor (`WhatsAppMockNotifier` `:18` atau `EmailMockNotifier` `:35`).

### 3. Mengapa memakai interface (`ABC`) dan dependency injection?
Interface memastikan setiap implementasi mematuhi kontrak method yang sama (`ILogTracker`, `PaymentMethod`, `INotifier`, `IAIEvaluator`). Dengan menyuntikkan objek lewat constructor (DIP), kita mudah menukar implementasi (mis. `MockAIEvaluator` ↔ `RuleBasedEvaluator` atau `WhatsAppMockNotifier` ↔ `EmailMockNotifier`) dan mudah melakukan *mocking* saat unit test.

### 4. Bagaimana proses branch, commit, merge, dan tag di proyek ini?
Repositori diinisialisasi di `main` dengan commit awal, lalu tiap fitur dikerjakan di branch terpisah (`feat/audit-log`, `feat/database`, `feat/authentication`, `feat/api`, `feat/ai-evaluator`, `feat/frontend`, `feat/websocket`, `feat/csr-ssr`, `feat/testing-ci`, `feat/docs-deploy`), digabung kembali ke `main` dengan `git merge --no-ff` agar riwayat merge terlihat jelas tanpa menghapus branch. Tag `v1.0.0` menandai milestone selesai Audit Log.

### 5. Apa perbedaan lapisan Presentation, Business Logic, dan Data Access?
- **Presentation** (`backend/presentation/routes.py`, `backend/presentation/handlers.py`): menerima HTTP request, validasi Pydantic, mengatur status HTTP, dan menangkap domain error.
- **Business Logic** (`backend/business_logic/service.py`, `backend/solid/order_processor.py`): menjalankan seluruh aturan bisnis (urutan status cucian, perhitungan harga backend, larangan bayar ganda, syarat ulasan).
- **Data Access** (`backend/data_access/repository.py`, `backend/data_access/database.py`): menyimpan dan mengambil data dari PostgreSQL memakai SQLAlchemy ORM.

### 6. Bagaimana rancangan database dan koneksinya?
PostgreSQL dipilih karena transaksi ACID, foreign key kuat, dan tipe `NUMERIC(12,2)` presisi untuk uang. Koneksi dibuat dari `DATABASE_URL` di `.env` melalui SQLAlchemy 2 (`backend/data_access/database.py:12` `Base`, `:42` `get_db()`). Skema 10 tabel (`users`, `customers`, `services`, `orders`, `order_items`, `payments`, `order_status_history`, `reviews`, `ai_evaluations`, `audit_logs`) dikelola dengan migration Alembic di `database/migrations/versions/0001_initial_schema.py`.

### 7. Bagaimana FastAPI dan Pydantic memvalidasi input?
Skema di `backend/schemas/dto.py` menentukan tipe dan batas tiap field—contohnya `OrderCreateRequest` (`:124`) membatasi `customer_id > 0`, `service_id > 0`, `weight_kg` antara `0.5`–`50`, dan `notes` maks 200 karakter; `CustomerCreateRequest` (`:71`) memvalidasi `phone` dengan regex `^[0-9]{10,13}$`. Jika gagal, FastAPI memicu `RequestValidationError` yang diformat rapi menjadi **HTTP 422** di `backend/presentation/handlers.py`.

### 8. Bagaimana AI Evaluator menghasilkan dan memvalidasi data?
`MockAIEvaluator` (`backend/ai_evaluator/evaluator.py:32`) menghitung kemiripan kata ulasan terhadap 5 kata kriteria (`bersih`, `wangi`, `rapi`, `cepat`, `ramah`) lalu mengonversi skor menjadi grade `A`/`B`/`C`/`D`. Hasilnya **selalu divalidasi ulang** memakai skema Pydantic `GradingSummary` (`:10`) sebelum disimpan. Implementasi kedua `RuleBasedEvaluator` (`:62`) membuktikan evaluator bisa diganti lewat `IAIEvaluator` (`:18`).

### 9. Bagaimana mekanisme Retry, Exponential Backoff, dan Fallback bekerja?
`RetryRunner` (`backend/retry_fallback/runner.py:54`) dengan `backoff_seconds=(1.0, 2.0, 4.0)` (`:60`) menjalankan `run_with_fallback()` (`:92`): 1 percobaan awal + maksimal 3 retry dengan jeda tidur 1, 2, 4 detik (`:127`) **hanya** untuk error sementara (`TimeoutError`, `ConnectionError`, `TransientServiceError`). Error validasi Pydantic tidak di-retry. Jika seluruh percobaan gagal, fallback lokal dijalankan dengan penanda `source: "fallback"`, dan setiap percobaan dicatat sebagai JSON per baris di `logs/retry_fallback.jsonl`.

### 10. Bagaimana WebSocket memperbarui data real-time?
Server Node.js + Socket.IO (`websocket-server/server.js`) mengelola koneksi di `io.on("connection", ...)` (`:100`) untuk menghitung klien aktif, mengirim riwayat pesan bertimestamp `[HH:MM:SS] Pengirim: Pesan`, serta menjalankan `setInterval(..., 5000)` (`:128`) untuk mem-broadcast ringkasan antrean tiap 5 detik (label `simulasi` jika backend mati). FastAPI mengirim perubahan status lewat `POST /internal/events` (`:84`) yang dilindungi `x-internal-token`.

### 11. Apa perbedaan CSR dan SSR pada LaundryKu?
- **`/csr`** (`frontend/src/app/csr/page.tsx`): HTML awal dikirim tanpa data layanan, lalu `useEffect` (`:14`) memanggil `apiFetch` (`:18`) di browser sehingga muncul loading state sebelum kartu layanan dirender.
- **`/ssr`** (`frontend/src/app/ssr/page.tsx`): memakai `export const dynamic = "force-dynamic"` (`:6`) dan `fetch(..., { cache: "no-store" })` (`:12`) sehingga server mengambil data dulu dan mengirim HTML yang sudah berisi katalog layanan lengkap.

### 12. Apa fungsi FCP dan LCP?
- **FCP (First Contentful Paint)**: waktu dari halaman mulai dimuat sampai browser menampilkan konten pertama (teks/elemen visual apa pun).
- **LCP (Largest Contentful Paint)**: waktu sampai elemen konten terbesar di area pandang utama (mis. judul/kartu katalog layanan) selesai ditampilkan. Keduanya membantu membandingkan pengalaman kecepatan awal pengguna antara CSR dan SSR.

---

## 5 Latihan Perubahan Kecil untuk Oral Code Defense

1. **Menambah Metode Pembayaran Baru (`QRIS`)**
   - Tambahkan class `QrisPayment(PaymentMethod)` di `backend/solid/payment_methods.py` dengan `code = "QRIS"`.
   - Daftarkan di `create_default_payment_methods()`.
   - Perbarui `Literal` di `PaymentCreateRequest` (`backend/schemas/dto.py`), constraint `ck_payments_method` lewat migration Alembic baru, dan opsi `<select>` di frontend.
   - Uji dengan Pytest tanpa menyentuh `OrderProcessor`.

2. **Mengubah Batas Maksimal Berat Cucian dari 50 kg ke 30 kg**
   - Ubah `le=Decimal("50")` → `le=Decimal("30")` di `backend/schemas/dto.py` (`OrderCreateRequest` & `OrderUpdateRequest`).
   - Ubah validasi `Decimal("50")` → `Decimal("30")` di `backend/solid/order_processor.py` dan `backend/business_logic/service.py`.
   - Tambahkan migration Alembic untuk `ck_order_items_weight_range` dan sesuaikan `max="30"` di `frontend/src/app/orders/page.tsx`.
   - Uji bahwa input `weight_kg: 35` sekarang mengembalikan HTTP `422`.

3. **Menambah Kata Kunci Baru pada `MockAIEvaluator` (mis. `"harum"`)**
   - Tambahkan `"harum"` ke tuple `CRITERIA_KEYWORDS` di `backend/ai_evaluator/evaluator.py`.
   - Sesuaikan ekspektasi test di `backend/tests/test_ai_and_retry.py` dan jalankan `pytest backend/tests/test_ai_and_retry.py`.

4. **Mengubah Interval Broadcast WebSocket dari 5 detik menjadi 10 detik**
   - Ubah nilai `5000` menjadi `10000` pada `setInterval` di `websocket-server/server.js`.
   - Perbarui teks deskripsi `"Interval 10 Detik"` di `frontend/src/app/monitoring/page.tsx`.

5. **Menambah Filter `"DIBATALKAN"` Khusus atau Status Highlight di Dashboard**
   - Buka `frontend/src/app/orders/page.tsx` atau `frontend/src/services/format.ts` (`getStatusBadgeClass`).
   - Ubah kelas warna badge atau tambahkan tombol filter cepat per status lalu verifikasi responsif di browser.

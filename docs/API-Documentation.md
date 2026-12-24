# Dokumentasi REST API — LaundryKu

Base URL lokal: `http://localhost:8000`
Swagger/OpenAPI interaktif: `http://localhost:8000/docs`

Autentikasi: Bearer JWT (`Authorization: Bearer <token>`) atau cookie `HttpOnly` `laundryku_token` setelah memanggil `POST /api/auth/login`.

## Tabel Endpoint

| Method | Endpoint | Peran | Fungsi |
|---|---|---|---|
| GET | `/health` | Publik | Cek status server backend |
| GET | `/api/dev/trigger-500` | Dev only | Simulasi error 500 untuk pengujian audit log (404 di produksi) |
| POST | `/api/auth/login` | Publik | Login dan menerima JWT + cookie HttpOnly |
| POST | `/api/auth/logout` | Publik | Menghapus cookie sesi |
| GET | `/api/auth/me` | ADMIN, KASIR | Profil user yang sedang login |
| GET | `/api/users` | ADMIN | Daftar user (search, role filter, pagination) |
| GET | `/api/users/{id}` | ADMIN | Detail satu user |
| POST | `/api/users` | ADMIN | Membuat user baru (`201 Created`) |
| PUT/PATCH | `/api/users/{id}` | ADMIN | Memperbarui data/status/password user |
| DELETE | `/api/users/{id}` | ADMIN | Menghapus user tanpa riwayat transaksi |
| GET | `/api/customers` | ADMIN, KASIR | Daftar pelanggan (search, pagination) |
| GET | `/api/customers/{id}` | ADMIN, KASIR | Detail pelanggan + riwayat pesanan |
| POST | `/api/customers` | ADMIN, KASIR | Tambah pelanggan (`201 Created`, HP unik 10–13 digit) |
| PUT/PATCH | `/api/customers/{id}` | ADMIN, KASIR | Edit data pelanggan |
| DELETE | `/api/customers/{id}` | ADMIN, KASIR | Hapus pelanggan tanpa pesanan |
| GET | `/api/services` | ADMIN, KASIR | Daftar layanan laundry |
| GET | `/api/services/{id}` | ADMIN, KASIR | Detail layanan |
| POST | `/api/services` | ADMIN | Tambah layanan (`201 Created`) |
| PUT/PATCH | `/api/services/{id}` | ADMIN | Edit/nonaktifkan layanan |
| DELETE | `/api/services/{id}` | ADMIN | Hapus layanan tanpa transaksi |
| GET | `/api/orders` | ADMIN, KASIR | Daftar pesanan (search, filter status, pagination) |
| GET | `/api/orders/{id}` | ADMIN, KASIR | Detail pesanan (item, bayar, riwayat, ulasan, AI eval) |
| POST | `/api/orders` | ADMIN, KASIR | Buat pesanan baru (`201 Created`, token UUID unik) |
| PUT/PATCH | `/api/orders/{id}` | ADMIN, KASIR | Ubah detail pesanan saat `DITERIMA` & belum lunas |
| PATCH | `/api/orders/{id}/status` | ADMIN, KASIR | Perpindahan status berurutan / batal saat `DITERIMA` |
| DELETE | `/api/orders/{id}` | ADMIN, KASIR | Hapus pesanan belum lunas (`DITERIMA`/`DIBATALKAN`) |
| GET | `/api/payments` | ADMIN, KASIR | Daftar pembayaran (search, filter metode, pagination) |
| GET | `/api/payments/{id}` | ADMIN, KASIR | Detail pembayaran |
| POST | `/api/payments` | ADMIN, KASIR | Catat pembayaran lunas (`201 Created`, anti bayar ganda) |
| PUT/PATCH | `/api/payments/{id}` | ADMIN, KASIR | Perbarui metode/referensi |
| DELETE | `/api/payments/{id}` | ADMIN | Hapus pembayaran (selain pesanan `SELESAI`) |
| GET | `/api/dashboard` | ADMIN, KASIR | Ringkasan KPI, grafik 7 hari, status, layanan terlaris |
| GET | `/api/reports` | ADMIN | Laporan pendapatan, layanan terlaris, status |
| GET | `/api/reports/export/revenue.csv` | ADMIN | Ekspor CSV laporan pendapatan |
| GET | `/api/reports/export/services.csv` | ADMIN | Ekspor CSV layanan terlaris |
| GET | `/api/audit-logs/summary` | ADMIN | Ringkasan `MemoryLogTracker` (total, 200/404/500, IP unik) |
| GET | `/api/audit-logs` | ADMIN | Riwayat `audit_logs` PostgreSQL (filter status, pagination) |
| GET | `/api/audit-logs/retry` | ADMIN | Riwayat log JSONL retry & fallback |
| GET/PATCH | `/api/admin/simulations` | ADMIN (dev) | Toggle simulasi kegagalan AI & notifikasi |
| GET | `/api/public/summary` | Publik | Katalog layanan & ringkasan antrean tanpa PII |
| GET | `/api/public/track/{token}` | Publik | Pelacakan status pesanan via UUID token |
| POST | `/api/public/orders/{token}/review` | Publik | Kirim ulasan (status `SELESAI`, 1×) + evaluasi AI |

## Contoh Request & Response

### `POST /api/orders` (201 Created)
Request:
```json
{
  "customer_id": 1,
  "service_id": 2,
  "weight_kg": 3.5,
  "notes": "Pisahkan baju putih"
}
```
Response (`201`):
```json
{
  "id": 7,
  "order_code": "LDY-20261224-0007",
  "tracking_token": "9d2c4f1e-1234-4a5b-8c9d-0123456789ab",
  "customer_id": 1,
  "customer_name": "Budi Santoso",
  "customer_phone": "081234567801",
  "status": "DITERIMA",
  "total_price": 31500.0,
  "notes": "Pisahkan baju putih",
  "items": [
    {
      "id": 7,
      "service_id": 2,
      "service_name": "Cuci Komplit",
      "weight_kg": 3.5,
      "unit_price": 9000.0,
      "subtotal": 31500.0
    }
  ],
  "payment": null
}
```

### `POST /api/orders` — Validasi Gagal (`weight_kg: 100` → 422 Unprocessable Entity)
```json
{
  "detail": "Validasi input gagal. Periksa kembali data yang dikirim.",
  "errors": [
    {
      "field": "body.weight_kg",
      "message": "Input should be less than or equal to 50"
    }
  ]
}
```

### `POST /api/customers` — Nomor HP Duplikat (`409 Conflict`)
```json
{
  "detail": "Nomor HP pelanggan sudah terdaftar.",
  "error_type": "DuplicateDataError"
}
```

### `POST /api/public/orders/{token}/review` (`201 Created`)
Request:
```json
{
  "rating": 5,
  "comment": "Cucian sangat bersih, wangi, rapi, cepat, dan pelayanannya ramah!",
  "reviewer_name": "Budi Santoso"
}
```
Response (`201`):
```json
{
  "id": 3,
  "rating": 5,
  "comment": "Cucian sangat bersih, wangi, rapi, cepat, dan pelayanannya ramah!",
  "reviewer_name": "Budi Santoso",
  "evaluation": {
    "grade": "A",
    "similarity_score": 1.0,
    "notes": "Pelayanan dinilai sangat baik. Kata kunci positif: bersih, wangi, rapi, cepat, ramah.",
    "evaluator_name": "MockAIEvaluator",
    "source": "primary",
    "attempts": 1
  }
}
```

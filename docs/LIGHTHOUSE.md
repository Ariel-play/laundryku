# Panduan Pengujian CSR vs SSR & Lighthouse

Dokumen ini memandu pengukuran nyata performa **CSR** (`/csr`) dan **SSR** (`/ssr`) yang sama-sama menggunakan komponen `PublicServiceCatalog` tanpa menampilkan data pribadi pelanggan.

> [!IMPORTANT]
> Angka hasil Lighthouse **tidak boleh dikarang**. Sel tabel di bawah sengaja berstatus `BELUM DIUJI` sampai Anda menjalankan pengujian langsung di Chrome Incognito.

## 1. Jalankan Production Build
Pastikan backend FastAPI sudah berjalan di `http://localhost:8000`, lalu pada folder `frontend/` jalankan:

```bash
cd frontend
npm run build
npm start
```

## 2. Pengaturan Chrome DevTools & Lighthouse
1. Buka jendela **Chrome Incognito** baru (agar ekstensi browser tidak memengaruhi hasil).
2. Buka DevTools (`F12`).
3. Pada tab **Network**, aktifkan throttling **Fast 3G** (pada versi Chrome terbaru dinamai **Slow 4G**).
4. Buka tab **Lighthouse**:
   - Mode: `Navigation (Default)`
   - Device: `Desktop` atau `Mobile` (gunakan perangkat yang **sama** untuk kedua halaman)
   - Category: centang `Performance`
   - Throttling: pilih **DevTools throttling**
5. Jalankan analisis untuk:
   - `http://localhost:3000/csr`
   - `http://localhost:3000/ssr`
6. Simpan juga bukti **View Page Source** (`Ctrl+U`) masing-masing halaman untuk menunjukkan HTML awal `/ssr` sudah berisi daftar layanan sedangkan `/csr` baru menampilkan placeholder/loading sebelum JavaScript berjalan.

## 3. Tabel Hasil Pengukuran

| Halaman | First Contentful Paint (FCP) | Largest Contentful Paint (LCP) | Performance Score | Status |
|---|---|---|---|---|
| `/csr` (Client-Side Rendering) | BELUM DIUJI | BELUM DIUJI | BELUM DIUJI | Menunggu pengujian manual |
| `/ssr` (Server-Side Rendering) | BELUM DIUJI | BELUM DIUJI | BELUM DIUJI | Menunggu pengujian manual |

## 4. Tempat Screenshot Bukti
- `docs/screenshots/lighthouse-csr.png` — *(belum diambil)*
- `docs/screenshots/lighthouse-ssr.png` — *(belum diambil)*
- `docs/screenshots/view-source-csr.png` — *(belum diambil)*
- `docs/screenshots/view-source-ssr.png` — *(belum diambil)*

## 5. Panduan Analisis (diisi setelah angka nyata diperoleh)
- **FCP (First Contentful Paint)**: mengukur waktu hingga elemen teks/konten pertama tampil di layar.
- **LCP (Largest Contentful Paint)**: mengukur waktu hingga elemen visual terbesar (judul/kartu katalog utama) selesai dirender.
- Bandingkan mengapa `/ssr` biasanya menampilkan konten lebih cepat pada koneksi lambat: server mengirim HTML yang sudah terisi data layanan dari `GET /api/public/summary` dengan `cache: "no-store"`, sementara `/csr` harus mengunduh dan mengeksekusi JavaScript dulu lalu melakukan `fetch` tambahan dari browser sebelum kartu layanan muncul.

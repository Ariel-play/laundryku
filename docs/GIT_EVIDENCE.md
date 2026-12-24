# Bukti Git & Environment (GIT_EVIDENCE.md)

Panduan pengambilan screenshot untuk bukti **Materi 3 — Git & Environment**.

## 1. Daftar Screenshot yang Harus Anda Ambil
1. **Repository di GitHub** — tampilan halaman utama repo (setelah push ke GitHub).
2. **Riwayat Commit (`git log`)** — grafik branch, merge `--no-ff`, dan tag `v1.0.0`.
3. **Daftar Branch (`git branch -a`)** — menunjukkan `main` dan branch fitur tidak dihapus (`feat/audit-log`, `feat/database`, `feat/authentication`, `feat/api`, `feat/ai-evaluator`, `feat/frontend`, `feat/websocket`, `feat/csr-ssr`, `feat/testing-ci`, `feat/docs-deploy`).
4. **Bukti Merge `--no-ff`** — output `git show --stat` atau graf `merge: gabungkan feat/audit-log ke main`.
5. **Bukti Tag `v1.0.0`** — output `git tag -l` dan `git show v1.0.0 --no-patch`.
6. **Bukti Environment Aman** — output `python backend/check_env.py` (memperlihatkan panjang `SECRET_TOKEN` tanpa menampilkan nilainya) dan bukti `.env` tidak muncul di `git ls-files`.
7. **Pipeline GitHub Actions** — tampilan tab *Actions* berwarna hijau setelah Anda push ke GitHub.

## 2. Perintah untuk Menampilkan Bukti
```bash
# Riwayat commit lengkap dengan graf, branch, dan tag
git log --oneline --graph --decorate --all

# Daftar seluruh branch (pastikan tidak ada branch fitur yang dihapus)
git branch -a

# Bukti merge --no-ff fitur audit-log
git log --merges --oneline

# Bukti tag v1.0.0
git tag -n
git show v1.0.0 --no-patch

# Bukti file .env tidak terlacak oleh Git
git ls-files | grep -E "^\.env$" || echo "AMAN: .env tidak di-commit"

# Bukti membaca SECRET_TOKEN tanpa mencetak nilainya
python backend/check_env.py
```

## 3. Isi `.gitignore`
```gitignore
.venv/
venv/
__pycache__/
*.pyc
*.pyo
*.pyd
.pytest_cache/
.ruff_cache/

.env
.env.local
.env.*.local
!.env.example

node_modules/
dist/
build/
.next/
out/
coverage/

logs/*.jsonl
logs/*.log
!logs/.gitkeep

.DS_Store
Thumbs.db
.vscode/
.idea/
*.swp
```

## 4. Isi `.env.example`
Lihat file [`.env.example`](../.env.example) di root repositori (seluruh nilai rahasia berupa placeholder aman, tidak ada kredensial asli).

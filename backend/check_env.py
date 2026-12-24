"""Skrip verifikasi environment: membaca SECRET_TOKEN tanpa mencetak nilainya."""

import os
from pathlib import Path

from dotenv import load_dotenv

# Muat file .env dari root repositori
ROOT_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT_DIR / ".env"


def check_secret_token() -> bool:
    """Memeriksa keberadaan SECRET_TOKEN tanpa menampilkan isinya ke layar/log."""
    load_dotenv(dotenv_path=ENV_PATH, override=False)
    token = os.getenv("SECRET_TOKEN", "").strip()
    if not token:
        print("STATUS: SECRET_TOKEN belum dikonfigurasi.")
        return False
    print(f"STATUS: SECRET_TOKEN terbaca (panjang: {len(token)} karakter, nilai disembunyikan).")
    return True


if __name__ == "__main__":
    is_ok = check_secret_token()
    raise SystemExit(0 if is_ok else 1)

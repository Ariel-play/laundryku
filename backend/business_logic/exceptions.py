"""Custom exception domain LaundryKu untuk membedakan kesalahan bisnis, validasi, dan sistem."""


class LaundryError(Exception):
    """Base exception untuk seluruh error domain aplikasi."""

    status_code: int = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class BusinessRuleError(LaundryError):
    """Aturan bisnis dilanggar (HTTP 400)."""

    status_code = 400


class InvalidStatusTransitionError(BusinessRuleError):
    """Perpindahan status cucian melompat, mundur, atau tidak diizinkan (HTTP 400)."""

    status_code = 400


class PaymentError(BusinessRuleError):
    """Kesalahan proses pembayaran (nominal kurang, metode tidak valid, atau sudah lunas)."""

    status_code = 400


class DuplicateDataError(LaundryError):
    """Data unik sudah terdaftar, misalnya nomor HP atau username (HTTP 409)."""

    status_code = 409


class DataNotFoundError(LaundryError):
    """Data yang diminta tidak ditemukan di database (HTTP 404)."""

    status_code = 404


class AuthenticationError(LaundryError):
    """Kredensial login tidak valid atau akun nonaktif (HTTP 401)."""

    status_code = 401


class AuthorizationError(LaundryError):
    """Pengguna tidak memiliki hak akses (HTTP 403)."""

    status_code = 403


class RateLimitError(LaundryError):
    """Terlalu banyak percobaan login dalam waktu singkat (HTTP 429)."""

    status_code = 429

"""Utilitas keamanan: hash password bcrypt, pembuatan & verifikasi JWT, dan RBAC."""

from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.api.config import get_settings
from backend.data_access.database import get_db
from backend.data_access.repository import LaundryRepository
from backend.models.entities import User

bearer_scheme = HTTPBearer(auto_error=False)
AUTH_COOKIE_NAME = "laundryku_token"


def hash_password(plain_password: str) -> str:
    """Menghasilkan hash bcrypt aman dengan salt acak."""
    hashed = bcrypt.hashpw(plain_password.encode("utf-8"), bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Memverifikasi kecocokan password mentah dengan hash bcrypt."""
    try:
        return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        return False


def create_access_token(user_id: int, role: str, username: str) -> str:
    """Membuat JWT dengan klaim subjek, peran, dan masa berlaku."""
    settings = get_settings()
    if not settings.jwt_secret_key:
        raise RuntimeError("JWT_SECRET_KEY belum dikonfigurasi pada environment.")
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": str(user_id),
        "role": role,
        "username": username,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Memvalidasi tanda tangan & masa berlaku JWT."""
    settings = get_settings()
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Sesi login telah berakhir. Silakan login kembali.",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token autentikasi tidak valid.",
        ) from exc


def extract_token(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials],
) -> Optional[str]:
    """Mengambil JWT dari header Bearer atau cookie HttpOnly."""
    if credentials and credentials.scheme.lower() == "bearer" and credentials.credentials:
        return credentials.credentials
    return request.cookies.get(AUTH_COOKIE_NAME)


def get_current_user(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Dependency FastAPI: mengembalikan user aktif yang sedang login."""
    token = extract_token(request, credentials)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autentikasi diperlukan untuk mengakses fitur ini.",
        )
    payload = decode_access_token(token)
    user_id = int(payload.get("sub", "0"))
    repo = LaundryRepository(db)
    user = repo.get_user_by_id(user_id)
    if not user or not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Akun tidak ditemukan atau tidak aktif.",
        )
    # Simpan user_id pada request.state agar tercatat pada audit_logs
    request.state.user_id = user.id
    return user


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Factory dependency RBAC untuk membatasi endpoint berdasarkan peran."""
    normalized = {role.upper() for role in allowed_roles}

    def _checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role.upper() not in normalized:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Anda tidak memiliki hak akses untuk tindakan ini.",
            )
        return current_user

    return _checker

"""Handler global pada lapisan Presentation untuk memetakan domain exception ke HTTP response."""

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError

from backend.business_logic.exceptions import LaundryError


def register_exception_handlers(app: FastAPI) -> None:
    """Mendaftarkan seluruh handler error secara terpusat."""

    @app.exception_handler(LaundryError)
    async def laundry_error_handler(request: Request, exc: LaundryError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.message, "error_type": exc.__class__.__name__},
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Format ulang pesan validasi Pydantic agar ringkas dan tidak membocorkan objek internal
        errors = [
            {
                "field": ".".join(str(part) for part in err.get("loc", [])),
                "message": err.get("msg", "Input tidak valid"),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=422,
            content={
                "detail": "Validasi input gagal. Periksa kembali data yang dikirim.",
                "errors": errors,
            },
        )

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(request: Request, exc: IntegrityError) -> JSONResponse:
        return JSONResponse(
            status_code=409,
            content={"detail": "Data melanggar batasan keunikan atau relasi database."},
        )

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        # Jangan pernah menampilkan stack trace atau kredensial ke klien
        return JSONResponse(
            status_code=500,
            content={"detail": "Terjadi kesalahan internal pada server."},
        )

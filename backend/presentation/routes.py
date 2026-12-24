"""Lapisan Presentation: seluruh endpoint REST API LaundryKu."""

from datetime import date
import math
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

from backend.ai_evaluator.service import ReviewEvaluationService, build_resilient_notifier
from backend.api.config import get_settings
from backend.api.security import AUTH_COOKIE_NAME, get_current_user, require_roles
from backend.api.ws_client import publish_ws_event
from backend.audit_log.tracker import memory_log_tracker
from backend.business_logic.service import LaundryService
from backend.data_access.database import get_db
from backend.data_access.repository import LaundryRepository
from backend.models.entities import Order, Payment, Review, User
from backend.retry_fallback.runner import read_recent_retry_logs, simulation_state
from backend.schemas.dto import (
    AuditLogItemResponse,
    CustomerCreateRequest,
    CustomerDetailResponse,
    CustomerResponse,
    CustomerUpdateRequest,
    LoginRequest,
    LoginResponse,
    MessageResponse,
    OrderCreateRequest,
    OrderResponse,
    OrderStatusUpdateRequest,
    OrderUpdateRequest,
    PaginatedResponse,
    PaymentCreateRequest,
    PaymentListItemResponse,
    PaymentUpdateRequest,
    PublicTrackResponse,
    ReviewCreateRequest,
    ReviewResponse,
    ServiceCreateRequest,
    ServiceResponse,
    ServiceUpdateRequest,
    UserCreateRequest,
    UserResponse,
    UserUpdateRequest,
)
from backend.solid.notifiers import WhatsAppMockNotifier

router = APIRouter()


def get_service(db: Session = Depends(get_db)) -> LaundryService:
    """Factory service dengan notifier yang dibungkus retry/backoff & fallback."""
    repo = LaundryRepository(db)
    notifier = WhatsAppMockNotifier()
    return LaundryService(
        repo=repo,
        notifier=notifier,
        notify_wrapper=build_resilient_notifier(notifier),
        ws_publisher=publish_ws_event,
    )


def _paginate(items: list[Any], total: int, page: int, page_size: int) -> dict[str, Any]:
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": max(1, math.ceil(total / page_size)) if page_size > 0 else 1,
    }


def _serialize_review(review: Optional[Review]) -> Optional[dict[str, Any]]:
    if not review:
        return None
    eval_data = None
    if review.evaluation:
        ev = review.evaluation
        eval_data = {
            "grade": ev.grade,
            "similarity_score": ev.similarity_score,
            "notes": ev.notes,
            "evaluator_name": ev.evaluator_name,
            "source": ev.source,
            "attempts": ev.attempts,
            "created_at": ev.created_at,
        }
    return {
        "id": review.id,
        "rating": review.rating,
        "comment": review.comment,
        "reviewer_name": review.reviewer_name,
        "created_at": review.created_at,
        "evaluation": eval_data,
    }


def serialize_order(order: Order) -> dict[str, Any]:
    return {
        "id": order.id,
        "order_code": order.order_code,
        "tracking_token": order.tracking_token,
        "customer_id": order.customer_id,
        "customer_name": order.customer.name,
        "customer_phone": order.customer.phone,
        "status": order.status,
        "total_price": float(order.total_price),
        "notes": order.notes,
        "created_at": order.created_at,
        "updated_at": order.updated_at,
        "items": [
            {
                "id": it.id,
                "service_id": it.service_id,
                "service_name": it.service.name if it.service else "-",
                "weight_kg": float(it.weight_kg),
                "unit_price": float(it.unit_price),
                "subtotal": float(it.subtotal),
            }
            for it in order.items
        ],
        "payment": (
            {
                "id": order.payment.id,
                "order_id": order.payment.order_id,
                "method": order.payment.method,
                "amount_due": float(order.payment.amount_due),
                "amount_paid": float(order.payment.amount_paid),
                "change_amount": float(order.payment.change_amount),
                "status": order.payment.status,
                "reference_code": order.payment.reference_code,
                "paid_at": order.payment.paid_at,
            }
            if order.payment
            else None
        ),
        "status_history": [
            {
                "id": h.id,
                "from_status": h.from_status,
                "to_status": h.to_status,
                "note": h.note,
                "changed_by": h.changed_by.full_name if h.changed_by else "Sistem",
                "changed_at": h.changed_at,
            }
            for h in order.status_history
        ],
        "review": _serialize_review(order.review),
    }


def _serialize_payment_item(payment: Payment) -> dict[str, Any]:
    return {
        "id": payment.id,
        "order_id": payment.order_id,
        "order_code": payment.order.order_code,
        "customer_name": payment.order.customer.name,
        "method": payment.method,
        "amount_due": float(payment.amount_due),
        "amount_paid": float(payment.amount_paid),
        "change_amount": float(payment.change_amount),
        "status": payment.status,
        "reference_code": payment.reference_code,
        "paid_at": payment.paid_at,
    }


# ==================== SISTEM ====================
@router.get("/health", tags=["Sistem"])
def health_check() -> dict[str, str]:
    settings = get_settings()
    return {"status": "ok", "app": "LaundryKu", "env": settings.app_env}


@router.get("/api/dev/trigger-500", tags=["Pengembangan"])
def trigger_500_for_demo() -> dict[str, str]:
    """Hanya aktif di mode development/test untuk menguji audit log status 500."""
    if not get_settings().is_development:
        raise HTTPException(status_code=404, detail="Endpoint tidak ditemukan.")
    raise RuntimeError("Simulasi error 500 mode development.")


# ==================== AUTH ====================
@router.post("/api/auth/login", response_model=LoginResponse, tags=["Autentikasi"])
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    service: LaundryService = Depends(get_service),
):
    client_ip = request.client.host if request.client else "unknown"
    result = service.login(payload.username, payload.password, client_ip=client_ip)
    settings = get_settings()
    response.set_cookie(
        key=AUTH_COOKIE_NAME,
        value=result["access_token"],
        httponly=True,
        samesite="lax",
        secure=not settings.is_development,
        max_age=settings.jwt_expire_minutes * 60,
        path="/",
    )
    request.state.user_id = result["user"].id
    return result


@router.post("/api/auth/logout", response_model=MessageResponse, tags=["Autentikasi"])
def logout(response: Response):
    response.delete_cookie(key=AUTH_COOKIE_NAME, path="/")
    return {"detail": "Logout berhasil."}


@router.get("/api/auth/me", response_model=UserResponse, tags=["Autentikasi"])
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


# ==================== USERS (ADMIN) ====================
@router.get("/api/users", response_model=PaginatedResponse, tags=["User"])
def list_users(
    search: str = "",
    role: str = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    _: User = Depends(require_roles("ADMIN")),
    service: LaundryService = Depends(get_service),
):
    items, total = service.list_users(search=search, role=role, page=page, page_size=page_size)
    return _paginate([UserResponse.model_validate(u) for u in items], total, page, page_size)


@router.get("/api/users/{user_id}", response_model=UserResponse, tags=["User"])
def get_user(
    user_id: int,
    _: User = Depends(require_roles("ADMIN")),
    service: LaundryService = Depends(get_service),
):
    return service.get_user(user_id)


@router.post(
    "/api/users",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["User"],
)
def create_user(
    payload: UserCreateRequest,
    _: User = Depends(require_roles("ADMIN")),
    service: LaundryService = Depends(get_service),
):
    return service.create_user(
        full_name=payload.full_name,
        username=payload.username,
        email=payload.email,
        password=payload.password,
        role=payload.role,
    )


@router.put("/api/users/{user_id}", response_model=UserResponse, tags=["User"])
@router.patch("/api/users/{user_id}", response_model=UserResponse, tags=["User"])
def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    _: User = Depends(require_roles("ADMIN")),
    service: LaundryService = Depends(get_service),
):
    return service.update_user(
        user_id=user_id,
        full_name=payload.full_name,
        email=payload.email,
        role=payload.role,
        is_active=payload.is_active,
        password=payload.password,
    )


@router.delete("/api/users/{user_id}", response_model=MessageResponse, tags=["User"])
def delete_user(
    user_id: int,
    current_user: User = Depends(require_roles("ADMIN")),
    service: LaundryService = Depends(get_service),
):
    service.delete_user(user_id, actor_id=current_user.id)
    return {"detail": "User berhasil dihapus."}


# ==================== CUSTOMERS ====================
@router.get("/api/customers", response_model=PaginatedResponse, tags=["Pelanggan"])
def list_customers(
    search: str = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    items, total = service.list_customers(search=search, page=page, page_size=page_size)
    return _paginate([CustomerResponse.model_validate(c) for c in items], total, page, page_size)


@router.get("/api/customers/{customer_id}", response_model=CustomerDetailResponse, tags=["Pelanggan"])
def get_customer_detail(
    customer_id: int,
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    data = service.get_customer_detail(customer_id)
    return {
        "customer": CustomerResponse.model_validate(data["customer"]),
        "orders": [
            {
                "id": o.id,
                "order_code": o.order_code,
                "status": o.status,
                "total_price": float(o.total_price),
                "is_paid": o.payment is not None and o.payment.status == "LUNAS",
                "service_name": o.items[0].service.name if o.items and o.items[0].service else "-",
                "created_at": o.created_at,
            }
            for o in data["orders"]
        ],
    }


@router.post(
    "/api/customers",
    response_model=CustomerResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Pelanggan"],
)
def create_customer(
    payload: CustomerCreateRequest,
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    return service.create_customer(payload.name, payload.phone, payload.address)


@router.put("/api/customers/{customer_id}", response_model=CustomerResponse, tags=["Pelanggan"])
@router.patch("/api/customers/{customer_id}", response_model=CustomerResponse, tags=["Pelanggan"])
def update_customer(
    customer_id: int,
    payload: CustomerUpdateRequest,
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    return service.update_customer(customer_id, payload.name, payload.phone, payload.address)


@router.delete("/api/customers/{customer_id}", response_model=MessageResponse, tags=["Pelanggan"])
def delete_customer(
    customer_id: int,
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    service.delete_customer(customer_id)
    return {"detail": "Pelanggan berhasil dihapus."}


# ==================== SERVICES ====================
@router.get("/api/services", response_model=PaginatedResponse, tags=["Layanan"])
def list_services(
    search: str = "",
    active_only: bool = False,
    page: int = Query(1, ge=1),
    page_size: int = Query(50, ge=1, le=100),
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    items, total = service.list_services(
        search=search, active_only=active_only, page=page, page_size=page_size
    )
    return _paginate([ServiceResponse.model_validate(s) for s in items], total, page, page_size)


@router.get("/api/services/{service_id}", response_model=ServiceResponse, tags=["Layanan"])
def get_service_detail(
    service_id: int,
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    return service.get_service(service_id)


@router.post(
    "/api/services",
    response_model=ServiceResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Layanan"],
)
def create_service(
    payload: ServiceCreateRequest,
    _: User = Depends(require_roles("ADMIN")),
    service: LaundryService = Depends(get_service),
):
    return service.create_service(
        payload.name, payload.description, payload.price_per_kg, payload.estimated_hours
    )


@router.put("/api/services/{service_id}", response_model=ServiceResponse, tags=["Layanan"])
@router.patch("/api/services/{service_id}", response_model=ServiceResponse, tags=["Layanan"])
def update_service(
    service_id: int,
    payload: ServiceUpdateRequest,
    _: User = Depends(require_roles("ADMIN")),
    service: LaundryService = Depends(get_service),
):
    return service.update_service(
        service_id=service_id,
        name=payload.name,
        description=payload.description,
        price_per_kg=payload.price_per_kg,
        estimated_hours=payload.estimated_hours,
        is_active=payload.is_active,
    )


@router.delete("/api/services/{service_id}", response_model=MessageResponse, tags=["Layanan"])
def delete_service(
    service_id: int,
    _: User = Depends(require_roles("ADMIN")),
    service: LaundryService = Depends(get_service),
):
    service.delete_service(service_id)
    return {"detail": "Layanan berhasil dihapus."}


# ==================== ORDERS ====================
@router.get("/api/orders", response_model=PaginatedResponse, tags=["Pesanan"])
def list_orders(
    search: str = "",
    status_filter: str = Query("", alias="status"),
    customer_id: Optional[int] = Query(None, gt=0),
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    items, total = service.list_orders(
        search=search,
        status=status_filter,
        customer_id=customer_id,
        page=page,
        page_size=page_size,
    )
    return _paginate([serialize_order(o) for o in items], total, page, page_size)


@router.get("/api/orders/{order_id}", response_model=OrderResponse, tags=["Pesanan"])
def get_order(
    order_id: int,
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    return serialize_order(service.get_order(order_id))


@router.post(
    "/api/orders",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Pesanan"],
)
def create_order(
    payload: OrderCreateRequest,
    current_user: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    order = service.create_order(
        customer_id=payload.customer_id,
        service_id=payload.service_id,
        weight_kg=payload.weight_kg,
        created_by_user_id=current_user.id,
        notes=payload.notes,
    )
    return serialize_order(order)


@router.put("/api/orders/{order_id}", response_model=OrderResponse, tags=["Pesanan"])
@router.patch("/api/orders/{order_id}", response_model=OrderResponse, tags=["Pesanan"])
def update_order(
    order_id: int,
    payload: OrderUpdateRequest,
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    return serialize_order(
        service.update_order(
            order_id=order_id,
            service_id=payload.service_id,
            weight_kg=payload.weight_kg,
            notes=payload.notes,
        )
    )


@router.patch("/api/orders/{order_id}/status", response_model=OrderResponse, tags=["Pesanan"])
def update_order_status(
    order_id: int,
    payload: OrderStatusUpdateRequest,
    current_user: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    return serialize_order(
        service.change_order_status(
            order_id=order_id,
            new_status=payload.status,
            changed_by_user_id=current_user.id,
            note=payload.note,
        )
    )


@router.delete("/api/orders/{order_id}", response_model=MessageResponse, tags=["Pesanan"])
def delete_order(
    order_id: int,
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    service.delete_order(order_id)
    return {"detail": "Pesanan berhasil dihapus."}


# ==================== PAYMENTS ====================
@router.get("/api/payments", response_model=PaginatedResponse, tags=["Pembayaran"])
def list_payments(
    search: str = "",
    method: str = "",
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=100),
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    items, total = service.list_payments(search=search, method=method, page=page, page_size=page_size)
    return _paginate([_serialize_payment_item(p) for p in items], total, page, page_size)


@router.get("/api/payments/{payment_id}", response_model=PaymentListItemResponse, tags=["Pembayaran"])
def get_payment(
    payment_id: int,
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    return _serialize_payment_item(service.get_payment(payment_id))


@router.post(
    "/api/payments",
    response_model=PaymentListItemResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Pembayaran"],
)
def create_payment(
    payload: PaymentCreateRequest,
    current_user: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    payment = service.create_payment(
        order_id=payload.order_id,
        method=payload.method,
        amount_paid=payload.amount_paid,
        processed_by_user_id=current_user.id,
        reference_code=payload.reference_code,
    )
    loaded = service.get_payment(payment.id)
    return _serialize_payment_item(loaded)


@router.put("/api/payments/{payment_id}", response_model=PaymentListItemResponse, tags=["Pembayaran"])
@router.patch("/api/payments/{payment_id}", response_model=PaymentListItemResponse, tags=["Pembayaran"])
def update_payment(
    payment_id: int,
    payload: PaymentUpdateRequest,
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
):
    service.update_payment(payment_id, payload.method, payload.reference_code)
    return _serialize_payment_item(service.get_payment(payment_id))


@router.delete("/api/payments/{payment_id}", response_model=MessageResponse, tags=["Pembayaran"])
def delete_payment(
    payment_id: int,
    _: User = Depends(require_roles("ADMIN")),
    service: LaundryService = Depends(get_service),
):
    service.delete_payment(payment_id)
    return {"detail": "Catatan pembayaran berhasil dihapus."}


# ==================== DASHBOARD & REPORTS ====================
@router.get("/api/dashboard", tags=["Dashboard"])
def get_dashboard(
    _: User = Depends(require_roles("ADMIN", "KASIR")),
    service: LaundryService = Depends(get_service),
) -> dict[str, Any]:
    return service.get_dashboard_summary()


@router.get("/api/reports", tags=["Laporan"])
def get_reports(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    _: User = Depends(require_roles("ADMIN")),
    service: LaundryService = Depends(get_service),
) -> dict[str, Any]:
    return service.get_reports(start_date=start_date, end_date=end_date)


@router.get("/api/reports/export/revenue.csv", tags=["Laporan"])
def export_revenue_csv(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
    _: User = Depends(require_roles("ADMIN")),
    service: LaundryService = Depends(get_service),
):
    csv_text = service.export_revenue_csv(start_date=start_date, end_date=end_date)
    return PlainTextResponse(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="laporan-pendapatan.csv"'},
    )


@router.get("/api/reports/export/services.csv", tags=["Laporan"])
def export_services_csv(
    _: User = Depends(require_roles("ADMIN")),
    service: LaundryService = Depends(get_service),
):
    csv_text = service.export_services_csv()
    return PlainTextResponse(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="laporan-layanan-terlaris.csv"'},
    )


# ==================== AUDIT LOG (ADMIN) ====================
@router.get("/api/audit-logs/summary", tags=["Audit Log"])
def get_audit_log_summary(
    _: User = Depends(require_roles("ADMIN")),
) -> dict[str, Any]:
    return memory_log_tracker.get_summary()


@router.get("/api/audit-logs", response_model=PaginatedResponse, tags=["Audit Log"])
def list_audit_logs(
    status_code: Optional[int] = Query(None, ge=100, le=599),
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    _: User = Depends(require_roles("ADMIN")),
    db: Session = Depends(get_db),
):
    repo = LaundryRepository(db)
    items, total = repo.list_audit_logs(status_code=status_code, page=page, page_size=page_size)
    return _paginate([AuditLogItemResponse.model_validate(item) for item in items], total, page, page_size)


@router.get("/api/audit-logs/retry", tags=["Audit Log"])
def get_retry_logs(
    limit: int = Query(30, ge=1, le=200),
    _: User = Depends(require_roles("ADMIN")),
) -> dict[str, Any]:
    return {"items": read_recent_retry_logs(limit=limit)}


@router.get("/api/admin/simulations", tags=["Pengembangan"])
def get_simulations(
    _: User = Depends(require_roles("ADMIN")),
) -> dict[str, Any]:
    return {
        "is_development": get_settings().is_development,
        **simulation_state.snapshot(),
    }


@router.patch("/api/admin/simulations", tags=["Pengembangan"])
def update_simulations(
    payload: dict[str, bool],
    _: User = Depends(require_roles("ADMIN")),
) -> dict[str, Any]:
    if not get_settings().is_development:
        raise HTTPException(
            status_code=403,
            detail="Simulasi kegagalan hanya aktif pada mode development.",
        )
    if "ai_simulate_failure" in payload:
        simulation_state.ai_simulate_failure = bool(payload["ai_simulate_failure"])
    if "notifier_simulate_failure" in payload:
        simulation_state.notifier_simulate_failure = bool(payload["notifier_simulate_failure"])
    return {
        "is_development": True,
        **simulation_state.snapshot(),
    }


# ==================== PUBLIC (TANPA LOGIN) ====================
@router.get("/api/public/summary", tags=["Publik"])
def get_public_summary(service: LaundryService = Depends(get_service)) -> dict[str, Any]:
    """Ringkasan publik untuk CSR, SSR, dan WebSocket (tanpa data pribadi)."""
    return service.get_public_summary()


@router.get("/api/public/track/{token}", response_model=PublicTrackResponse, tags=["Publik"])
def track_order(token: str, service: LaundryService = Depends(get_service)):
    order = service.get_order_by_token(token)
    serialized = serialize_order(order)
    return {
        "order_code": serialized["order_code"],
        "customer_name": serialized["customer_name"],
        "status": serialized["status"],
        "total_price": serialized["total_price"],
        "is_paid": serialized["payment"] is not None and serialized["payment"]["status"] == "LUNAS",
        "notes": serialized["notes"],
        "created_at": serialized["created_at"],
        "updated_at": serialized["updated_at"],
        "items": serialized["items"],
        "status_history": serialized["status_history"],
        "review": serialized["review"],
    }


@router.post(
    "/api/public/orders/{token}/review",
    response_model=ReviewResponse,
    status_code=status.HTTP_201_CREATED,
    tags=["Publik"],
)
def submit_public_review(
    token: str,
    payload: ReviewCreateRequest,
    service: LaundryService = Depends(get_service),
):
    """Pelanggan memberi ulasan setelah SELESAI → dievaluasi AI dengan retry & fallback."""
    order = service.get_order_by_token(token)
    service.validate_review_allowed(order)

    eval_service = ReviewEvaluationService()
    grading, outcome, evaluator_name = eval_service.evaluate(payload.comment)

    review = service.save_review_with_ai_result(
        order=order,
        rating=payload.rating,
        comment=payload.comment,
        reviewer_name=payload.reviewer_name,
        grade=grading.grade,
        similarity_score=grading.similarity_score,
        notes=grading.notes,
        evaluator_name=evaluator_name,
        source=outcome.source,
        attempts=outcome.attempts,
    )
    return _serialize_review(review)

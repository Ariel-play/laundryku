"""Skema Pydantic v2 untuk validasi ketat request & response REST API (Materi 6)."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal, Optional
import uuid

from pydantic import BaseModel, ConfigDict, Field, field_validator


# ==================== AUTH ====================
class LoginRequest(BaseModel):
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=1, max_length=128)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    full_name: str
    username: str
    email: str
    role: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


class UserCreateRequest(BaseModel):
    full_name: str = Field(..., min_length=3, max_length=100)
    username: str = Field(..., min_length=3, max_length=50)
    email: str = Field(..., min_length=5, max_length=120)
    password: str = Field(..., min_length=6, max_length=128)
    role: Literal["ADMIN", "KASIR"] = "KASIR"

    @field_validator("email")
    @classmethod
    def check_email_format(cls, value: str) -> str:
        clean = value.strip().lower()
        if "@" not in clean or "." not in clean.split("@")[-1]:
            raise ValueError("Format email tidak valid.")
        return clean


class UserUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(None, min_length=3, max_length=100)
    email: Optional[str] = Field(None, min_length=5, max_length=120)
    role: Optional[Literal["ADMIN", "KASIR"]] = None
    is_active: Optional[bool] = None
    password: Optional[str] = Field(None, min_length=6, max_length=128)

    @field_validator("email")
    @classmethod
    def check_optional_email(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        clean = value.strip().lower()
        if "@" not in clean or "." not in clean.split("@")[-1]:
            raise ValueError("Format email tidak valid.")
        return clean


# ==================== CUSTOMERS ====================
class CustomerCreateRequest(BaseModel):
    name: str = Field(..., min_length=3, max_length=100)
    phone: str = Field(..., pattern=r"^[0-9]{10,13}$")
    address: str = Field(default="", max_length=500)


class CustomerUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=3, max_length=100)
    phone: Optional[str] = Field(None, pattern=r"^[0-9]{10,13}$")
    address: Optional[str] = Field(None, max_length=500)


class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    phone: str
    address: str
    created_at: datetime
    updated_at: datetime


# ==================== SERVICES ====================
class ServiceCreateRequest(BaseModel):
    name: str = Field(..., min_length=3, max_length=100)
    description: str = Field(default="", max_length=500)
    price_per_kg: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    estimated_hours: int = Field(default=24, gt=0, le=720)


class ServiceUpdateRequest(BaseModel):
    name: Optional[str] = Field(None, min_length=3, max_length=100)
    description: Optional[str] = Field(None, max_length=500)
    price_per_kg: Optional[Decimal] = Field(None, gt=0, max_digits=12, decimal_places=2)
    estimated_hours: Optional[int] = Field(None, gt=0, le=720)
    is_active: Optional[bool] = None


class ServiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    price_per_kg: Decimal
    estimated_hours: int
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ==================== ORDERS ====================
class OrderCreateRequest(BaseModel):
    customer_id: int = Field(..., gt=0)
    service_id: int = Field(..., gt=0)
    weight_kg: Decimal = Field(..., ge=Decimal("0.5"), le=Decimal("50"))
    notes: str = Field(default="", max_length=200)


class OrderUpdateRequest(BaseModel):
    service_id: Optional[int] = Field(None, gt=0)
    weight_kg: Optional[Decimal] = Field(None, ge=Decimal("0.5"), le=Decimal("50"))
    notes: Optional[str] = Field(None, max_length=200)


class OrderStatusUpdateRequest(BaseModel):
    status: Literal[
        "DITERIMA",
        "DICUCI",
        "DIKERINGKAN",
        "DISETRIKA",
        "SIAP_DIAMBIL",
        "SELESAI",
        "DIBATALKAN",
    ]
    note: str = Field(default="", max_length=200)


class OrderItemResponse(BaseModel):
    id: int
    service_id: int
    service_name: str
    weight_kg: float
    unit_price: float
    subtotal: float


class OrderStatusHistoryResponse(BaseModel):
    id: int
    from_status: Optional[str]
    to_status: str
    note: str
    changed_by: Optional[str]
    changed_at: datetime


class PaymentSummaryResponse(BaseModel):
    id: int
    order_id: int
    method: str
    amount_due: float
    amount_paid: float
    change_amount: float
    status: str
    reference_code: Optional[str]
    paid_at: datetime


class AIEvaluationResponse(BaseModel):
    grade: Literal["A", "B", "C", "D"]
    similarity_score: float = Field(..., ge=0.0, le=1.0)
    notes: str
    evaluator_name: str
    source: Literal["primary", "fallback"]
    attempts: int
    created_at: datetime


class ReviewResponse(BaseModel):
    id: int
    rating: int
    comment: str
    reviewer_name: str
    created_at: datetime
    evaluation: Optional[AIEvaluationResponse] = None


class OrderResponse(BaseModel):
    id: int
    order_code: str
    tracking_token: uuid.UUID
    customer_id: int
    customer_name: str
    customer_phone: str
    status: str
    total_price: float
    notes: str
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemResponse]
    payment: Optional[PaymentSummaryResponse] = None
    status_history: list[OrderStatusHistoryResponse]
    review: Optional[ReviewResponse] = None


class CustomerDetailResponse(BaseModel):
    customer: CustomerResponse
    orders: list[dict[str, Any]]


# ==================== PAYMENTS ====================
class PaymentCreateRequest(BaseModel):
    order_id: int = Field(..., gt=0)
    method: Literal["TUNAI", "TRANSFER", "EWALLET"]
    amount_paid: Decimal = Field(..., gt=0, max_digits=12, decimal_places=2)
    reference_code: Optional[str] = Field(default=None, max_length=64)


class PaymentUpdateRequest(BaseModel):
    method: Optional[Literal["TUNAI", "TRANSFER", "EWALLET"]] = None
    reference_code: Optional[str] = Field(default=None, max_length=64)


class PaymentListItemResponse(BaseModel):
    id: int
    order_id: int
    order_code: str
    customer_name: str
    method: str
    amount_due: float
    amount_paid: float
    change_amount: float
    status: str
    reference_code: Optional[str]
    paid_at: datetime


# ==================== PUBLIC TRACKING & REVIEW ====================
class PublicTrackResponse(BaseModel):
    order_code: str
    customer_name: str
    status: str
    total_price: float
    is_paid: bool
    notes: str
    created_at: datetime
    updated_at: datetime
    items: list[OrderItemResponse]
    status_history: list[OrderStatusHistoryResponse]
    review: Optional[ReviewResponse] = None


class ReviewCreateRequest(BaseModel):
    rating: int = Field(..., ge=1, le=5)
    comment: str = Field(..., min_length=3, max_length=500)
    reviewer_name: str = Field(default="Pelanggan", min_length=2, max_length=100)


# ==================== PAGINATION & AUDIT ====================
class PaginatedResponse(BaseModel):
    items: list[Any]
    total: int
    page: int
    page_size: int
    total_pages: int


class AuditLogItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ip_address: str
    endpoint: str
    method: str
    status_code: int
    user_id: Optional[int]
    action: str
    detail: str
    created_at: datetime


class MessageResponse(BaseModel):
    detail: str

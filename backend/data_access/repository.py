"""Lapisan Data Access: seluruh query CRUD & agregasi SQLAlchemy terpusat di sini."""

import uuid
from datetime import date, datetime, time, timezone
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session, joinedload

from backend.models.entities import (
    AIEvaluation,
    AuditLog,
    Customer,
    Order,
    OrderItem,
    OrderStatusHistory,
    Payment,
    Review,
    Service,
    User,
)


class LaundryRepository:
    """Repository tunggal untuk mengakses 10 tabel PostgreSQL secara aman (parameterized ORM)."""

    def __init__(self, db: Session) -> None:
        self.db = db

    # ===================== USERS =====================
    def get_user_by_id(self, user_id: int) -> Optional[User]:
        return self.db.get(User, user_id)

    def get_user_by_username(self, username: str) -> Optional[User]:
        stmt = select(User).where(func.lower(User.username) == username.strip().lower())
        return self.db.scalar(stmt)

    def get_user_by_email(self, email: str) -> Optional[User]:
        stmt = select(User).where(func.lower(User.email) == email.strip().lower())
        return self.db.scalar(stmt)

    def list_users(
        self, search: str = "", role: str = "", page: int = 1, page_size: int = 10
    ) -> tuple[list[User], int]:
        stmt = select(User)
        if search:
            like = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(User.full_name.ilike(like), User.username.ilike(like), User.email.ilike(like))
            )
        if role:
            stmt = stmt.where(User.role == role.upper())
        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        items = list(
            self.db.scalars(
                stmt.order_by(User.id.asc()).offset((page - 1) * page_size).limit(page_size)
            )
        )
        return items, total

    def create_user(
        self, full_name: str, username: str, email: str, password_hash: str, role: str
    ) -> User:
        user = User(
            full_name=full_name.strip(),
            username=username.strip().lower(),
            email=email.strip().lower(),
            password_hash=password_hash,
            role=role.upper(),
            is_active=True,
        )
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return user

    def update_user(self, user: User, **fields: Any) -> User:
        for key, value in fields.items():
            if value is not None:
                setattr(user, key, value)
        self.db.commit()
        self.db.refresh(user)
        return user

    def delete_user(self, user: User) -> None:
        self.db.delete(user)
        self.db.commit()

    # ===================== CUSTOMERS =====================
    def get_customer_by_id(self, customer_id: int) -> Optional[Customer]:
        return self.db.get(Customer, customer_id)

    def get_customer_by_phone(self, phone: str) -> Optional[Customer]:
        stmt = select(Customer).where(Customer.phone == phone.strip())
        return self.db.scalar(stmt)

    def list_customers(
        self, search: str = "", page: int = 1, page_size: int = 10
    ) -> tuple[list[Customer], int]:
        stmt = select(Customer)
        if search:
            like = f"%{search.strip()}%"
            stmt = stmt.where(or_(Customer.name.ilike(like), Customer.phone.ilike(like)))
        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        items = list(
            self.db.scalars(
                stmt.order_by(desc(Customer.created_at), desc(Customer.id))
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        return items, total

    def create_customer(self, name: str, phone: str, address: str = "") -> Customer:
        customer = Customer(name=name.strip(), phone=phone.strip(), address=address.strip())
        self.db.add(customer)
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def update_customer(self, customer: Customer, **fields: Any) -> Customer:
        for key, value in fields.items():
            if value is not None:
                setattr(customer, key, value)
        self.db.commit()
        self.db.refresh(customer)
        return customer

    def delete_customer(self, customer: Customer) -> None:
        self.db.delete(customer)
        self.db.commit()

    def count_customers(self) -> int:
        return int(self.db.scalar(select(func.count(Customer.id))) or 0)

    def get_customer_orders(self, customer_id: int) -> list[Order]:
        stmt = (
            select(Order)
            .where(Order.customer_id == customer_id)
            .options(joinedload(Order.items).joinedload(OrderItem.service), joinedload(Order.payment))
            .order_by(desc(Order.created_at), desc(Order.id))
        )
        return list(self.db.scalars(stmt).unique())

    # ===================== SERVICES =====================
    def get_service_by_id(self, service_id: int) -> Optional[Service]:
        return self.db.get(Service, service_id)

    def get_service_by_name(self, name: str) -> Optional[Service]:
        stmt = select(Service).where(func.lower(Service.name) == name.strip().lower())
        return self.db.scalar(stmt)

    def list_services(
        self, search: str = "", active_only: bool = False, page: int = 1, page_size: int = 50
    ) -> tuple[list[Service], int]:
        stmt = select(Service)
        if active_only:
            stmt = stmt.where(Service.is_active.is_(True))
        if search:
            like = f"%{search.strip()}%"
            stmt = stmt.where(or_(Service.name.ilike(like), Service.description.ilike(like)))
        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        items = list(
            self.db.scalars(
                stmt.order_by(Service.id.asc()).offset((page - 1) * page_size).limit(page_size)
            )
        )
        return items, total

    def create_service(
        self, name: str, description: str, price_per_kg: Decimal, estimated_hours: int
    ) -> Service:
        service = Service(
            name=name.strip(),
            description=description.strip(),
            price_per_kg=price_per_kg,
            estimated_hours=estimated_hours,
            is_active=True,
        )
        self.db.add(service)
        self.db.commit()
        self.db.refresh(service)
        return service

    def update_service(self, service: Service, **fields: Any) -> Service:
        for key, value in fields.items():
            if value is not None:
                setattr(service, key, value)
        self.db.commit()
        self.db.refresh(service)
        return service

    def delete_service(self, service: Service) -> None:
        self.db.delete(service)
        self.db.commit()

    # ===================== ORDERS =====================
    def _order_detail_query(self):
        return select(Order).options(
            joinedload(Order.customer),
            joinedload(Order.created_by),
            joinedload(Order.items).joinedload(OrderItem.service),
            joinedload(Order.payment),
            joinedload(Order.status_history).joinedload(OrderStatusHistory.changed_by),
            joinedload(Order.review).joinedload(Review.evaluation),
        )

    def get_order_by_id(self, order_id: int) -> Optional[Order]:
        stmt = self._order_detail_query().where(Order.id == order_id)
        return self.db.scalars(stmt).unique().first()

    def get_order_by_token(self, tracking_token: uuid.UUID) -> Optional[Order]:
        stmt = self._order_detail_query().where(Order.tracking_token == tracking_token)
        return self.db.scalars(stmt).unique().first()

    def generate_order_code(self) -> str:
        today = datetime.now(timezone.utc).strftime("%Y%m%d")
        prefix = f"LDY-{today}-"
        count = int(
            self.db.scalar(
                select(func.count(Order.id)).where(Order.order_code.like(f"{prefix}%"))
            )
            or 0
        )
        return f"{prefix}{count + 1:04d}"

    def list_orders(
        self,
        search: str = "",
        status: str = "",
        customer_id: Optional[int] = None,
        page: int = 1,
        page_size: int = 10,
    ) -> tuple[list[Order], int]:
        stmt = select(Order).join(Order.customer)
        if status:
            stmt = stmt.where(Order.status == status.upper())
        if customer_id:
            stmt = stmt.where(Order.customer_id == customer_id)
        if search:
            like = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(Order.order_code.ilike(like), Customer.name.ilike(like), Customer.phone.ilike(like))
            )
        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0

        id_stmt = (
            stmt.with_only_columns(Order.id)
            .order_by(desc(Order.created_at), desc(Order.id))
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        ids = list(self.db.scalars(id_stmt))
        if not ids:
            return [], total
        orders = list(
            self.db.scalars(
                self._order_detail_query()
                .where(Order.id.in_(ids))
                .order_by(desc(Order.created_at), desc(Order.id))
            ).unique()
        )
        return orders, total

    def create_order_with_item(
        self,
        customer_id: int,
        created_by_user_id: int,
        service_id: int,
        weight_kg: Decimal,
        unit_price: Decimal,
        subtotal: Decimal,
        notes: str = "",
        order_code: Optional[str] = None,
    ) -> Order:
        """Membuat Order, OrderItem, dan riwayat awal DITERIMA dalam satu transaksi atomik."""
        code = order_code or self.generate_order_code()
        order = Order(
            order_code=code,
            tracking_token=uuid.uuid4(),
            customer_id=customer_id,
            created_by_user_id=created_by_user_id,
            status="DITERIMA",
            total_price=subtotal,
            notes=notes.strip(),
        )
        self.db.add(order)
        self.db.flush()

        item = OrderItem(
            order_id=order.id,
            service_id=service_id,
            weight_kg=weight_kg,
            unit_price=unit_price,
            subtotal=subtotal,
        )
        history = OrderStatusHistory(
            order_id=order.id,
            changed_by_user_id=created_by_user_id,
            from_status=None,
            to_status="DITERIMA",
            note="Pesanan diterima",
        )
        self.db.add_all([item, history])
        self.db.commit()
        return self.get_order_by_id(order.id)  # type: ignore[return-value]

    def update_order_details(
        self,
        order: Order,
        service_id: int,
        weight_kg: Decimal,
        unit_price: Decimal,
        subtotal: Decimal,
        notes: str,
    ) -> Order:
        if order.items:
            item = order.items[0]
            item.service_id = service_id
            item.weight_kg = weight_kg
            item.unit_price = unit_price
            item.subtotal = subtotal
        else:
            self.db.add(
                OrderItem(
                    order_id=order.id,
                    service_id=service_id,
                    weight_kg=weight_kg,
                    unit_price=unit_price,
                    subtotal=subtotal,
                )
            )
        order.total_price = subtotal
        order.notes = notes.strip()
        self.db.commit()
        return self.get_order_by_id(order.id)  # type: ignore[return-value]

    def update_order_status(
        self, order: Order, new_status: str, changed_by_user_id: int, note: str = ""
    ) -> Order:
        old_status = order.status
        order.status = new_status
        history = OrderStatusHistory(
            order_id=order.id,
            changed_by_user_id=changed_by_user_id,
            from_status=old_status,
            to_status=new_status,
            note=note.strip() or f"Status diperbarui ke {new_status}",
        )
        self.db.add(history)
        self.db.commit()
        return self.get_order_by_id(order.id)  # type: ignore[return-value]

    def delete_order(self, order: Order) -> None:
        self.db.delete(order)
        self.db.commit()

    # ===================== PAYMENTS =====================
    def get_payment_by_id(self, payment_id: int) -> Optional[Payment]:
        stmt = (
            select(Payment)
            .where(Payment.id == payment_id)
            .options(joinedload(Payment.order).joinedload(Order.customer))
        )
        return self.db.scalars(stmt).first()

    def get_payment_by_order_id(self, order_id: int) -> Optional[Payment]:
        stmt = select(Payment).where(Payment.order_id == order_id)
        return self.db.scalar(stmt)

    def list_payments(
        self, search: str = "", method: str = "", page: int = 1, page_size: int = 10
    ) -> tuple[list[Payment], int]:
        stmt = select(Payment).join(Payment.order).join(Order.customer)
        if method:
            stmt = stmt.where(Payment.method == method.upper())
        if search:
            like = f"%{search.strip()}%"
            stmt = stmt.where(
                or_(
                    Order.order_code.ilike(like),
                    Customer.name.ilike(like),
                    Payment.reference_code.ilike(like),
                )
            )
        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        items = list(
            self.db.scalars(
                stmt.options(joinedload(Payment.order).joinedload(Order.customer))
                .order_by(desc(Payment.paid_at), desc(Payment.id))
                .offset((page - 1) * page_size)
                .limit(page_size)
            ).unique()
        )
        return items, total

    def create_payment(
        self,
        order_id: int,
        processed_by_user_id: int,
        method: str,
        amount_due: Decimal,
        amount_paid: Decimal,
        change_amount: Decimal,
        reference_code: Optional[str] = None,
    ) -> Payment:
        payment = Payment(
            order_id=order_id,
            processed_by_user_id=processed_by_user_id,
            method=method.upper(),
            amount_due=amount_due,
            amount_paid=amount_paid,
            change_amount=change_amount,
            status="LUNAS",
            reference_code=reference_code,
        )
        self.db.add(payment)
        self.db.commit()
        self.db.refresh(payment)
        return payment

    def update_payment(self, payment: Payment, **fields: Any) -> Payment:
        for key, value in fields.items():
            if value is not None:
                setattr(payment, key, value)
        self.db.commit()
        self.db.refresh(payment)
        return payment

    def delete_payment(self, payment: Payment) -> None:
        self.db.delete(payment)
        self.db.commit()

    # ===================== REVIEWS & AI EVALUATIONS =====================
    def get_review_by_order_id(self, order_id: int) -> Optional[Review]:
        stmt = (
            select(Review)
            .where(Review.order_id == order_id)
            .options(joinedload(Review.evaluation))
        )
        return self.db.scalars(stmt).first()

    def create_review_with_evaluation(
        self,
        order_id: int,
        rating: int,
        comment: str,
        reviewer_name: str,
        grade: str,
        similarity_score: float,
        notes: str,
        evaluator_name: str,
        source: str,
        attempts: int,
    ) -> Review:
        review = Review(
            order_id=order_id,
            rating=rating,
            comment=comment.strip(),
            reviewer_name=reviewer_name.strip() or "Pelanggan",
        )
        self.db.add(review)
        self.db.flush()

        evaluation = AIEvaluation(
            review_id=review.id,
            grade=grade,
            similarity_score=similarity_score,
            notes=notes,
            evaluator_name=evaluator_name,
            source=source,
            attempts=attempts,
        )
        self.db.add(evaluation)
        self.db.commit()
        return self.get_review_by_order_id(order_id)  # type: ignore[return-value]

    # ===================== DASHBOARD & REPORTS =====================
    def get_status_counts(self) -> dict[str, int]:
        rows = self.db.execute(
            select(Order.status, func.count(Order.id)).group_by(Order.status)
        ).all()
        return {status: int(cnt) for status, cnt in rows}

    def get_today_order_count(self) -> int:
        start_utc = datetime.combine(date.today(), time.min, tzinfo=timezone.utc)
        stmt = select(func.count(Order.id)).where(Order.created_at >= start_utc)
        return int(self.db.scalar(stmt) or 0)

    def get_total_revenue(self) -> Decimal:
        stmt = select(func.coalesce(func.sum(Payment.amount_due), 0)).where(
            Payment.status == "LUNAS"
        )
        return Decimal(str(self.db.scalar(stmt) or 0))

    def get_revenue_by_period(
        self, start_date: Optional[date] = None, end_date: Optional[date] = None
    ) -> list[dict[str, Any]]:
        stmt = select(Payment).where(Payment.status == "LUNAS")
        if start_date:
            stmt = stmt.where(
                Payment.paid_at >= datetime.combine(start_date, time.min, tzinfo=timezone.utc)
            )
        if end_date:
            stmt = stmt.where(
                Payment.paid_at <= datetime.combine(end_date, time.max, tzinfo=timezone.utc)
            )
        payments = list(self.db.scalars(stmt.order_by(Payment.paid_at.asc())))
        grouped: dict[str, dict[str, Any]] = {}
        for p in payments:
            day_key = p.paid_at.date().isoformat()
            if day_key not in grouped:
                grouped[day_key] = {"date": day_key, "total_orders": 0, "revenue": Decimal("0.00")}
            grouped[day_key]["total_orders"] += 1
            grouped[day_key]["revenue"] += Decimal(str(p.amount_due))
        return [
            {"date": v["date"], "total_orders": v["total_orders"], "revenue": float(v["revenue"])}
            for v in grouped.values()
        ]

    def get_top_services(self, limit: int = 5) -> list[dict[str, Any]]:
        stmt = (
            select(
                Service.id,
                Service.name,
                func.count(OrderItem.id).label("total_orders"),
                func.coalesce(func.sum(OrderItem.weight_kg), 0).label("total_weight_kg"),
                func.coalesce(func.sum(OrderItem.subtotal), 0).label("total_revenue"),
            )
            .join(OrderItem, OrderItem.service_id == Service.id)
            .join(Order, Order.id == OrderItem.order_id)
            .where(Order.status != "DIBATALKAN")
            .group_by(Service.id, Service.name)
            .order_by(desc("total_orders"), desc("total_revenue"))
            .limit(limit)
        )
        rows = self.db.execute(stmt).all()
        return [
            {
                "service_id": r.id,
                "service_name": r.name,
                "total_orders": int(r.total_orders),
                "total_weight_kg": float(r.total_weight_kg),
                "total_revenue": float(r.total_revenue),
            }
            for r in rows
        ]

    def get_daily_revenue_last_n_days(self, days: int = 7) -> list[dict[str, Any]]:
        """Data ringkas pendapatan & pesanan N hari terakhir untuk grafik Dashboard."""
        today = date.today()
        from datetime import timedelta

        start_day = today - timedelta(days=days - 1)
        period = {row["date"]: row for row in self.get_revenue_by_period(start_day, today)}
        result = []
        for offset in range(days):
            current = start_day + timedelta(days=offset)
            key = current.isoformat()
            entry = period.get(key, {"date": key, "total_orders": 0, "revenue": 0.0})
            result.append(entry)
        return result

    # ===================== AUDIT LOGS =====================
    def save_audit_log(self, payload: dict[str, Any]) -> AuditLog:
        record = AuditLog(
            ip_address=str(payload.get("ip_address", "unknown"))[:64],
            endpoint=str(payload.get("endpoint", ""))[:255],
            method=str(payload.get("method", "GET"))[:10],
            status_code=int(payload.get("status_code", 200)),
            user_id=payload.get("user_id"),
            action=str(payload.get("action", ""))[:100],
            detail=str(payload.get("detail", ""))[:500],
        )
        self.db.add(record)
        self.db.commit()
        self.db.refresh(record)
        return record

    def list_audit_logs(
        self, status_code: Optional[int] = None, page: int = 1, page_size: int = 20
    ) -> tuple[list[AuditLog], int]:
        stmt = select(AuditLog)
        if status_code is not None:
            stmt = stmt.where(AuditLog.status_code == status_code)
        total = self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        items = list(
            self.db.scalars(
                stmt.order_by(desc(AuditLog.created_at), desc(AuditLog.id))
                .offset((page - 1) * page_size)
                .limit(page_size)
            )
        )
        return items, total

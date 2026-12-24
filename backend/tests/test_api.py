"""Pengujian REST API & validasi Pydantic (Materi 6)."""

from decimal import Decimal

from backend.api.security import create_access_token, hash_password
from backend.data_access.repository import LaundryRepository


def _auth_header(db_session, role: str = "ADMIN") -> tuple[dict[str, str], int]:
    repo = LaundryRepository(db_session)
    username = f"user_{role.lower()}"
    user = repo.get_user_by_username(username)
    if not user:
        user = repo.create_user(
            f"Pengguna {role}", username, f"{username}@laundryku.id", hash_password("Rahasia123!"), role
        )
    token = create_access_token(user.id, user.role, user.username)
    return {"Authorization": f"Bearer {token}"}, user.id


def test_order_validation_errors_return_422(client, db_session) -> None:
    """Field kosong, tipe salah, dan weight_kg=100 wajib mengembalikan 422."""
    headers, _ = _auth_header(db_session, "KASIR")

    # Field kosong
    r_empty = client.post("/api/orders", json={}, headers=headers)
    assert r_empty.status_code == 422

    # Tipe salah
    r_type = client.post(
        "/api/orders",
        json={"customer_id": "bukan-angka", "service_id": 1, "weight_kg": 2},
        headers=headers,
    )
    assert r_type.status_code == 422

    # Nilai di luar batas (weight_kg: 100 -> 422)
    r_bound = client.post(
        "/api/orders",
        json={"customer_id": 1, "service_id": 1, "weight_kg": 100, "notes": "Uji batas"},
        headers=headers,
    )
    assert r_bound.status_code == 422


def test_customer_duplicate_phone_returns_409(client, db_session) -> None:
    headers, _ = _auth_header(db_session, "KASIR")

    r1 = client.post(
        "/api/customers",
        json={"name": "Rina Marlina", "phone": "081234567899", "address": "Jl. Kenanga 5"},
        headers=headers,
    )
    assert r1.status_code == 201

    r_dup = client.post(
        "/api/customers",
        json={"name": "Rina Dua", "phone": "081234567899", "address": "Jl. Kenanga 6"},
        headers=headers,
    )
    assert r_dup.status_code == 409

    r_bad_phone = client.post(
        "/api/customers",
        json={"name": "Nomor Salah", "phone": "0812-abc", "address": ""},
        headers=headers,
    )
    assert r_bad_phone.status_code == 422


def test_order_lifecycle_and_rbac(client, db_session) -> None:
    admin_headers, _ = _auth_header(db_session, "ADMIN")
    kasir_headers, _ = _auth_header(db_session, "KASIR")

    # Kasir tidak boleh membuat layanan (403)
    r_forbidden = client.post(
        "/api/services",
        json={"name": "Cuci Kilat", "description": "", "price_per_kg": 12000, "estimated_hours": 6},
        headers=kasir_headers,
    )
    assert r_forbidden.status_code == 403

    # Admin membuat layanan
    r_svc = client.post(
        "/api/services",
        json={"name": "Cuci Komplit", "description": "Lengkap", "price_per_kg": 9000, "estimated_hours": 24},
        headers=admin_headers,
    )
    assert r_svc.status_code == 201
    svc_id = r_svc.json()["id"]

    # Kasir membuat pelanggan & pesanan (201 + tracking_token UUID)
    r_cust = client.post(
        "/api/customers",
        json={"name": "Tono Hartono", "phone": "081355556666", "address": "Jl. Pahlawan 8"},
        headers=kasir_headers,
    )
    assert r_cust.status_code == 201
    cust_id = r_cust.json()["id"]

    r_ord = client.post(
        "/api/orders",
        json={"customer_id": cust_id, "service_id": svc_id, "weight_kg": 3, "notes": "Rapi ya"},
        headers=kasir_headers,
    )
    assert r_ord.status_code == 201
    order = r_ord.json()
    assert order["total_price"] == float(Decimal("27000"))
    assert len(order["tracking_token"]) == 36

    # GET dari database mengembalikan 200
    r_get = client.get(f"/api/orders/{order['id']}", headers=kasir_headers)
    assert r_get.status_code == 200
    assert r_get.json()["order_code"] == order["order_code"]

    # Publik bisa melacak via token UUID tanpa login
    r_track = client.get(f"/api/public/track/{order['tracking_token']}")
    assert r_track.status_code == 200
    assert r_track.json()["status"] == "DITERIMA"

    # Tanpa login akses /api/orders -> 401
    assert client.get("/api/orders").status_code == 401

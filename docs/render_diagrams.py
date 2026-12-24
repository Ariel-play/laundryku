"""Skrip pembangkit diagram PNG tajam dari spesifikasi LaundryKu (tanpa internet)."""

from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Ellipse

OUT_DIR = Path(__file__).resolve().parent


def setup_canvas(width: float, height: float, title: str, subtitle: str):
    fig, ax = plt.subplots(figsize=(width, height), dpi=160)
    fig.patch.set_facecolor("#F8FAFC")
    ax.set_facecolor("#F8FAFC")
    ax.set_xlim(0, width)
    ax.set_ylim(0, height)
    ax.axis("off")

    ax.text(
        width / 2,
        height - 0.45,
        title,
        ha="center",
        va="top",
        fontsize=18,
        fontweight="bold",
        color="#0F172A",
    )
    ax.text(
        width / 2,
        height - 0.85,
        subtitle,
        ha="center",
        va="top",
        fontsize=10,
        color="#475569",
    )
    return fig, ax


def draw_entity(ax, x, y, w, header, rows, header_color="#0F766E"):
    """Menggambar kotak tabel ERD (koordinat y = posisi atas)."""
    row_h = 0.28
    header_h = 0.40
    total_h = header_h + len(rows) * row_h + 0.10
    bottom = y - total_h

    box = FancyBboxPatch(
        (x, bottom),
        w,
        total_h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        linewidth=1.3,
        edgecolor="#334155",
        facecolor="#FFFFFF",
        zorder=3,
    )
    ax.add_patch(box)

    hdr = FancyBboxPatch(
        (x, y - header_h),
        w,
        header_h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        linewidth=0,
        facecolor=header_color,
        zorder=4,
    )
    ax.add_patch(hdr)
    # Penutup sudut bawah header agar rata
    ax.add_patch(
        plt.Rectangle((x - 0.015, y - header_h - 0.01), w + 0.03, 0.12, color=header_color, zorder=4)
    )
    ax.text(
        x + w / 2,
        y - header_h / 2,
        header,
        ha="center",
        va="center",
        fontsize=9.5,
        fontweight="bold",
        color="#FFFFFF",
        zorder=5,
    )

    cy = y - header_h - 0.17
    for name, meta in rows:
        is_key = any(k in meta for k in ("PK", "FK", "UK"))
        color = "#0F172A" if is_key else "#334155"
        ax.text(
            x + 0.10,
            cy,
            name,
            ha="left",
            va="center",
            fontsize=7.3,
            fontfamily="monospace",
            fontweight="bold" if "PK" in meta else "normal",
            color=color,
            zorder=5,
        )
        ax.text(
            x + w - 0.10,
            cy,
            meta,
            ha="right",
            va="center",
            fontsize=6.8,
            fontfamily="monospace",
            color="#0F766E" if "PK" in meta else ("#B45309" if "FK" in meta else "#64748B"),
            zorder=5,
        )
        cy -= row_h

    return {"left": x, "right": x + w, "top": y, "bottom": bottom, "cx": x + w / 2, "cy": y - total_h / 2}


def connect(ax, p1, p2, label="", color="#475569", style="-", arrow="-|>", rad=0.0, lpos=0.5, lw=1.25):
    arr = FancyArrowPatch(
        p1,
        p2,
        arrowstyle=arrow,
        mutation_scale=11,
        linewidth=lw,
        linestyle=style,
        color=color,
        connectionstyle=f"arc3,rad={rad}",
        zorder=2,
    )
    ax.add_patch(arr)
    if label:
        lx = p1[0] + (p2[0] - p1[0]) * lpos
        ly = p1[1] + (p2[1] - p1[1]) * lpos
        ax.text(
            lx,
            ly + 0.10,
            label,
            ha="center",
            va="center",
            fontsize=7,
            color="#1E293B",
            bbox=dict(boxstyle="round,pad=0.15", facecolor="#F8FAFC", edgecolor="none", alpha=0.92),
            zorder=6,
        )


def render_erd():
    fig, ax = setup_canvas(
        18,
        12,
        "Entity Relationship Diagram (ERD) — LaundryKu",
        "PostgreSQL 18 | 10 Tabel Relasional | PK, FK, Unique, Check Constraint & Index",
    )

    users = draw_entity(
        ax, 0.7, 10.6, 3.6, "users",
        [
            ("id", "INT PK"),
            ("full_name", "VARCHAR"),
            ("username", "VARCHAR UK"),
            ("email", "VARCHAR UK"),
            ("password_hash", "VARCHAR"),
            ("role", "ADMIN|KASIR"),
            ("is_active", "BOOL"),
            ("created_at", "TIMESTAMP"),
            ("updated_at", "TIMESTAMP"),
        ],
        "#1E40AF",
    )
    customers = draw_entity(
        ax, 0.7, 7.2, 3.6, "customers",
        [
            ("id", "INT PK"),
            ("name", "VARCHAR >=3"),
            ("phone", "10-13 DIG UK"),
            ("address", "TEXT"),
            ("created_at", "TIMESTAMP"),
            ("updated_at", "TIMESTAMP"),
        ],
        "#0F766E",
    )
    services = draw_entity(
        ax, 0.7, 4.3, 3.6, "services",
        [
            ("id", "INT PK"),
            ("name", "VARCHAR UK"),
            ("description", "TEXT"),
            ("price_per_kg", "NUMERIC >0"),
            ("estimated_hours", "INT >0"),
            ("is_active", "BOOL"),
            ("created_at", "TIMESTAMP"),
            ("updated_at", "TIMESTAMP"),
        ],
        "#0F766E",
    )

    orders = draw_entity(
        ax, 6.2, 9.6, 4.1, "orders",
        [
            ("id", "INT PK"),
            ("order_code", "VARCHAR UK"),
            ("tracking_token", "UUID UK"),
            ("customer_id", "INT FK"),
            ("created_by_user_id", "INT FK"),
            ("status", "CHECK ENUM"),
            ("total_price", "NUMERIC >=0"),
            ("notes", "VARCHAR(200)"),
            ("created_at", "TIMESTAMP"),
            ("updated_at", "TIMESTAMP"),
        ],
        "#0369A1",
    )
    order_items = draw_entity(
        ax, 6.2, 5.5, 4.1, "order_items",
        [
            ("id", "INT PK"),
            ("order_id", "INT FK"),
            ("service_id", "INT FK"),
            ("weight_kg", "0.5 - 50.0"),
            ("unit_price", "SNAPSHOT >0"),
            ("subtotal", "NUMERIC >0"),
        ],
        "#0369A1",
    )
    audit_logs = draw_entity(
        ax, 6.2, 2.7, 4.1, "audit_logs",
        [
            ("id", "INT PK"),
            ("ip_address", "VARCHAR(64)"),
            ("endpoint", "REDACTED"),
            ("method", "VARCHAR(10)"),
            ("status_code", "INT"),
            ("user_id", "INT FK NULL"),
            ("action", "VARCHAR(100)"),
            ("detail", "SANITIZED"),
            ("created_at", "TIMESTAMP"),
        ],
        "#475569",
    )

    payments = draw_entity(
        ax, 12.6, 10.6, 4.6, "payments",
        [
            ("id", "INT PK"),
            ("order_id", "INT FK, UK"),
            ("processed_by_user_id", "INT FK"),
            ("method", "TUNAI|TRANSFER|EWALLET"),
            ("amount_due", "NUMERIC >=0"),
            ("amount_paid", ">= amount_due"),
            ("change_amount", "NUMERIC >=0"),
            ("status", "LUNAS|GAGAL"),
            ("reference_code", "VARCHAR NULL"),
            ("paid_at", "TIMESTAMP"),
            ("created_at", "TIMESTAMP"),
        ],
        "#7C2D12",
    )
    history = draw_entity(
        ax, 12.6, 6.6, 4.6, "order_status_history",
        [
            ("id", "INT PK"),
            ("order_id", "INT FK"),
            ("changed_by_user_id", "INT FK NULL"),
            ("from_status", "VARCHAR NULL"),
            ("to_status", "VARCHAR"),
            ("note", "VARCHAR"),
            ("changed_at", "TIMESTAMP"),
        ],
        "#0F766E",
    )
    reviews = draw_entity(
        ax, 12.6, 3.8, 4.6, "reviews",
        [
            ("id", "INT PK"),
            ("order_id", "INT FK, UK"),
            ("rating", "INT 1..5"),
            ("comment", "TEXT >=3"),
            ("reviewer_name", "VARCHAR"),
            ("created_at", "TIMESTAMP"),
        ],
        "#6D28D9",
    )
    ai_eval = draw_entity(
        ax, 12.6, 1.5, 4.6, "ai_evaluations",
        [
            ("id", "INT PK"),
            ("review_id", "INT FK, UK"),
            ("grade", "A|B|C|D"),
            ("similarity_score", "FLOAT 0..1"),
            ("notes", "TEXT"),
            ("evaluator_name", "VARCHAR"),
            ("source", "primary|fallback"),
            ("attempts", "INT >=1"),
            ("created_at", "TIMESTAMP"),
        ],
        "#6D28D9",
    )
    # Geser reviews dan ai_evaluations sedikit ke atas agar tidak terpotong batas bawah
    plt.close(fig)

    fig, ax = setup_canvas(
        18.5,
        13.2,
        "Entity Relationship Diagram (ERD) — LaundryKu",
        "PostgreSQL 18 | 10 Tabel Relasional | PK, FK, Unique, Check Constraint & Index",
    )
    users = draw_entity(ax, 0.7, 11.7, 3.7, "users", [
        ("id", "INT PK"), ("full_name", "VARCHAR"), ("username", "VARCHAR UK"),
        ("email", "VARCHAR UK"), ("password_hash", "VARCHAR"), ("role", "ADMIN|KASIR"),
        ("is_active", "BOOL"), ("created_at", "TIMESTAMP"), ("updated_at", "TIMESTAMP"),
    ], "#1E40AF")
    customers = draw_entity(ax, 0.7, 8.0, 3.7, "customers", [
        ("id", "INT PK"), ("name", "VARCHAR >=3"), ("phone", "10-13 DIG UK"),
        ("address", "TEXT"), ("created_at", "TIMESTAMP"), ("updated_at", "TIMESTAMP"),
    ], "#0F766E")
    services = draw_entity(ax, 0.7, 4.8, 3.7, "services", [
        ("id", "INT PK"), ("name", "VARCHAR UK"), ("description", "TEXT"),
        ("price_per_kg", "NUMERIC >0"), ("estimated_hours", "INT >0"),
        ("is_active", "BOOL"), ("created_at", "TIMESTAMP"), ("updated_at", "TIMESTAMP"),
    ], "#0F766E")

    orders = draw_entity(ax, 6.2, 11.0, 4.3, "orders", [
        ("id", "INT PK"), ("order_code", "VARCHAR UK"), ("tracking_token", "UUID UK"),
        ("customer_id", "INT FK"), ("created_by_user_id", "INT FK"),
        ("status", "CHECK ENUM"), ("total_price", "NUMERIC >=0"),
        ("notes", "VARCHAR(200)"), ("created_at", "TIMESTAMP"), ("updated_at", "TIMESTAMP"),
    ], "#0369A1")
    order_items = draw_entity(ax, 6.2, 6.6, 4.3, "order_items", [
        ("id", "INT PK"), ("order_id", "INT FK"), ("service_id", "INT FK"),
        ("weight_kg", "0.5 - 50.0"), ("unit_price", "SNAPSHOT >0"), ("subtotal", "NUMERIC >0"),
    ], "#0369A1")
    audit_logs = draw_entity(ax, 6.2, 3.6, 4.3, "audit_logs", [
        ("id", "INT PK"), ("ip_address", "VARCHAR(64)"), ("endpoint", "REDACTED"),
        ("method", "VARCHAR(10)"), ("status_code", "INT"), ("user_id", "INT FK NULL"),
        ("action", "VARCHAR(100)"), ("detail", "SANITIZED"), ("created_at", "TIMESTAMP"),
    ], "#475569")

    payments = draw_entity(ax, 12.8, 11.7, 4.9, "payments", [
        ("id", "INT PK"), ("order_id", "INT FK, UK"), ("processed_by_user_id", "INT FK"),
        ("method", "TUNAI|TRANSFER|EWALLET"), ("amount_due", "NUMERIC >=0"),
        ("amount_paid", ">= amount_due"), ("change_amount", "NUMERIC >=0"),
        ("status", "LUNAS|GAGAL"), ("reference_code", "VARCHAR NULL"),
        ("paid_at", "TIMESTAMP"), ("created_at", "TIMESTAMP"),
    ], "#9A3412")
    history = draw_entity(ax, 12.8, 7.6, 4.9, "order_status_history", [
        ("id", "INT PK"), ("order_id", "INT FK"), ("changed_by_user_id", "INT FK NULL"),
        ("from_status", "VARCHAR NULL"), ("to_status", "VARCHAR"),
        ("note", "VARCHAR"), ("changed_at", "TIMESTAMP"),
    ], "#0F766E")
    reviews = draw_entity(ax, 12.8, 5.05, 4.9, "reviews", [
        ("id", "INT PK"), ("order_id", "INT FK, UK"), ("rating", "INT 1..5"),
        ("comment", "TEXT >=3"), ("reviewer_name", "VARCHAR"), ("created_at", "TIMESTAMP"),
    ], "#6D28D9")
    ai_eval = draw_entity(ax, 12.8, 2.55, 4.9, "ai_evaluations", [
        ("id", "INT PK"), ("review_id", "INT FK, UK"), ("grade", "A|B|C|D"),
        ("similarity_score", "FLOAT 0..1"), ("notes", "TEXT"),
        ("evaluator_name", "VARCHAR"), ("source", "primary|fallback"),
        ("attempts", "INT >=1"), ("created_at", "TIMESTAMP"),
    ], "#6D28D9")

    # Relasi
    connect(ax, (users["right"], 10.6), (orders["left"], 10.0), "1 : N membuat")
    connect(ax, (users["right"], 11.1), (payments["left"], 11.1), "1 : N memproses", rad=-0.10, lpos=0.52)
    connect(ax, (users["right"], 9.1), (audit_logs["left"], 2.3), "1 : N memicu", color="#64748B", style="--", rad=-0.05, lpos=0.72)
    connect(ax, (customers["right"], 6.9), (orders["left"], 8.9), "1 : N memiliki")
    connect(ax, (services["right"], 3.8), (order_items["left"], 5.6), "1 : N dipakai di")
    connect(ax, (orders["cx"], orders["bottom"]), (order_items["cx"], order_items["top"]), "1 : N berisi", lpos=0.5)
    connect(ax, (orders["right"], 9.8), (payments["left"], 9.8), "1 : 0..1 dibayar")
    connect(ax, (orders["right"], 8.8), (history["left"], 6.4), "1 : N riwayat")
    connect(ax, (orders["right"], 8.1), (reviews["left"], 4.15), "1 : 0..1 ulasan", color="#6D28D9")
    connect(ax, (reviews["cx"], reviews["bottom"]), (ai_eval["cx"], ai_eval["top"]), "1 : 0..1 evaluasi", color="#6D28D9")

    ax.set_ylim(-0.7, 13.2)
    # Legenda
    ax.text(
        0.7, -0.35,
        "Catatan: PK = Primary Key | FK = Foreign Key | UK = Unique Key | snapshot harga disimpan di order_items.unit_price | token/password disamarkan di audit_logs",
        fontsize=8.2, color="#334155",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#E2E8F0", edgecolor="#CBD5E1"),
    )
    fig.savefig(OUT_DIR / "ERD.png", bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def render_class_diagram():
    fig, ax = setup_canvas(
        19,
        13.5,
        "Class Diagram & Penerapan SOLID — LaundryKu",
        "Abstraksi Interface (ABC), SRP, OCP, LSP, ISP, DIP, Immutable namedtuple & Retry/Fallback",
    )

    log_entry = draw_entity(ax, 0.6, 11.9, 3.8, "<<namedtuple>> LogEntry", [
        ("+ ip_address", "str"), ("+ endpoint", "str"), ("+ status_code", "int"),
    ], "#334155")
    ilog = draw_entity(ax, 0.6, 10.1, 3.8, "<<interface>> ILogTracker", [
        ("+ record_log(entry)", "void*"), ("+ get_frequency_by_status()", "dict*"),
    ], "#1E40AF")
    mem_log = draw_entity(ax, 0.6, 8.3, 3.8, "MemoryLogTracker", [
        ("- status_counts", "Counter"), ("- endpoints_by_status", "defaultdict"),
        ("- unique_ips", "set"), ("+ record_log(entry)", "void"),
        ("+ get_frequency_by_status()", "dict"), ("+ get_summary()", "dict"),
    ], "#0F766E")

    pay_abs = draw_entity(ax, 5.2, 11.9, 4.3, "<<abstract>> PaymentMethod (OCP/LSP)", [
        ("+ code", "str*"), ("+ process(due, paid)", "PaymentResult*"),
    ], "#1E40AF")
    cash = draw_entity(ax, 4.9, 10.0, 2.4, "CashPayment", [
        ("+ code", "'TUNAI'"), ("+ process()", "Result"),
    ], "#9A3412")
    transfer = draw_entity(ax, 7.45, 10.0, 2.6, "TransferPayment", [
        ("+ code", "'TRANSFER'"), ("+ process()", "Result"),
    ], "#9A3412")
    ewallet = draw_entity(ax, 5.9, 8.4, 3.2, "DigitalWalletPayment", [
        ("+ code", "'EWALLET'"), ("+ process()", "Result"),
    ], "#9A3412")

    irep = draw_entity(ax, 10.8, 11.9, 3.5, "<<interface>> IReportGenerator", [
        ("+ generate_revenue()", "dict*"), ("+ generate_top_services()", "list*"),
        ("+ generate_status_summary()", "list*"),
    ], "#1E40AF")
    iexp = draw_entity(ax, 14.8, 11.9, 3.5, "<<interface>> IDataExporter", [
        ("+ export_csv(rows, hdr)", "str*"),
    ], "#1E40AF")
    rep = draw_entity(ax, 10.8, 9.8, 3.5, "ReportGenerator (ISP)", [
        ("- repo", "LaundryRepository"), ("+ generate_revenue()", "dict"),
        ("+ generate_top_services()", "list"), ("+ generate_status_summary()", "list"),
    ], "#0F766E")
    csv_exp = draw_entity(ax, 14.8, 9.8, 3.5, "CsvDataExporter (ISP)", [
        ("+ export_csv(rows, hdr)", "str"),
    ], "#0F766E")

    inot = draw_entity(ax, 0.6, 5.4, 3.9, "<<interface>> INotifier (DIP)", [
        ("+ send(recipient, msg)", "dict*"),
    ], "#1E40AF")
    wa = draw_entity(ax, 0.6, 3.7, 2.4, "WhatsAppMock", [
        ("+ send()", "dict"),
    ], "#0F766E")
    mail = draw_entity(ax, 3.15, 3.7, 2.2, "EmailMock", [
        ("+ send()", "dict"),
    ], "#0F766E")

    proc = draw_entity(ax, 6.2, 5.7, 4.4, "OrderProcessor (SRP)", [
        ("- repo", "LaundryRepository"), ("- notifier", "INotifier"),
        ("- payment_methods", "dict[str,PM]"), ("+ create_order()", "Order"),
        ("+ transition_status()", "Order"), ("+ process_payment()", "Payment"),
    ], "#0369A1")
    repo = draw_entity(ax, 6.2, 2.6, 4.4, "LaundryRepository (Data Access)", [
        ("- db", "Session"), ("+ create/get/update/delete()", "Model"),
        ("+ save_audit_log()", "AuditLog"),
    ], "#475569")

    grading = draw_entity(ax, 11.4, 6.8, 3.4, "<<Pydantic>> GradingSummary", [
        ("+ grade", "Literal A|B|C|D"), ("+ similarity_score", "0.0..1.0"),
        ("+ notes", "str"),
    ], "#6D28D9")
    iai = draw_entity(ax, 15.1, 6.8, 3.3, "<<interface>> IAIEvaluator", [
        ("+ evaluate(comment)", "GradingSummary*"),
    ], "#1E40AF")
    mock_ai = draw_entity(ax, 14.3, 4.9, 2.2, "MockAIEvaluator", [
        ("+ evaluate()", "Summary"),
    ], "#6D28D9")
    rule_ai = draw_entity(ax, 16.65, 4.9, 2.0, "RuleBasedEval", [
        ("+ evaluate()", "Summary"),
    ], "#6D28D9")
    retry = draw_entity(ax, 11.4, 4.4, 2.7, "RetryRunner", [
        ("+ max_retries", "3"), ("+ backoff", "(1, 2, 4)s"),
        ("+ run_with_fallback()", "tuple"),
    ], "#9A3412")
    rev_svc = draw_entity(ax, 11.8, 2.2, 5.4, "ReviewEvaluationService", [
        ("- repo", "LaundryRepository"), ("- evaluator", "IAIEvaluator"),
        ("- retry_runner", "RetryRunner"), ("+ evaluate_and_save()", "AIEvaluation"),
    ], "#0369A1")

    # Relasi
    connect(ax, (mem_log["cx"], mem_log["top"]), (ilog["cx"], ilog["bottom"]), "implements", style="--")
    connect(ax, (mem_log["left"] + 0.15, mem_log["top"]), (log_entry["left"] + 0.15, log_entry["bottom"]), "", color="#64748B", style=":", rad=0.18)
    connect(ax, (cash["cx"], cash["top"]), (pay_abs["cx"] - 0.8, pay_abs["bottom"]), "extends")
    connect(ax, (transfer["cx"], transfer["top"]), (pay_abs["cx"] + 0.8, pay_abs["bottom"]), "extends")
    connect(ax, (ewallet["cx"], ewallet["top"]), (pay_abs["cx"], pay_abs["bottom"]), "", color="#9A3412")
    connect(ax, (rep["cx"], rep["top"]), (irep["cx"], irep["bottom"]), "implements", style="--")
    connect(ax, (csv_exp["cx"], csv_exp["top"]), (iexp["cx"], iexp["bottom"]), "implements", style="--")
    connect(ax, (wa["cx"], wa["top"]), (inot["cx"] - 0.4, inot["bottom"]), "impl", style="--")
    connect(ax, (mail["cx"], mail["top"]), (inot["cx"] + 0.5, inot["bottom"]), "impl", style="--")

    connect(ax, (proc["left"], 4.8), (inot["right"], 4.8), "DIP inject")
    connect(ax, (proc["cx"], 5.7), (ewallet["cx"], ewallet["bottom"]), "uses registry", color="#9A3412")
    connect(ax, (proc["cx"], proc["bottom"]), (repo["cx"], repo["top"]), "simpan lewat")
    connect(ax, (rep["left"] + 0.1, rep["bottom"]), (repo["right"] - 0.1, repo["top"] + 0.1), "baca data", color="#64748B", style=":", rad=-0.06, lpos=0.45)

    connect(ax, (mock_ai["cx"], mock_ai["top"]), (iai["cx"] - 0.4, iai["bottom"]), "impl", style="--", color="#6D28D9")
    connect(ax, (rule_ai["cx"], rule_ai["top"]), (iai["cx"] + 0.4, iai["bottom"]), "impl", style="--", color="#6D28D9")
    connect(ax, (iai["left"], 6.35), (grading["right"], 6.35), "return", style=":", color="#6D28D9", lpos=0.5)
    connect(ax, (rev_svc["left"], 1.3), (repo["right"], 1.3), "simpan", color="#475569")
    connect(ax, (rev_svc["cx"] - 1.2, rev_svc["top"]), (retry["cx"], retry["bottom"]), "retry", color="#9A3412")
    connect(ax, (rev_svc["right"] - 0.25, rev_svc["top"]), (iai["right"] - 0.15, iai["bottom"]), "DIP", color="#6D28D9", rad=0.22, lpos=0.3)

    ax.text(
        0.6, 0.35,
        "Garis utuh = pewarisan / asosiasi langsung | Garis putus-putus = implementasi interface | Garis titik = dependensi data | Tanpa isinstance() untuk OCP/LSP",
        fontsize=8.2, color="#334155",
        bbox=dict(boxstyle="round,pad=0.35", facecolor="#E2E8F0", edgecolor="#CBD5E1"),
    )
    fig.savefig(OUT_DIR / "ClassDiagram.png", bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


def render_use_case():
    fig, ax = setup_canvas(
        16,
        10.5,
        "Use Case Diagram — LaundryKu",
        "Aktor Admin, Kasir, Pelanggan (Tanpa Login), WebSocket Server & AI Evaluator Simulasi",
    )

    # Boundary sistem
    sys_box = FancyBboxPatch(
        (3.5, 0.8), 9.0, 8.3,
        boxstyle="round,pad=0.05,rounding_size=0.18",
        linewidth=2, edgecolor="#0F766E", facecolor="#FFFFFF", zorder=1,
    )
    ax.add_patch(sys_box)
    ax.text(8.0, 8.75, "Sistem Manajemen LaundryKu", ha="center", fontsize=11.5, fontweight="bold", color="#0F766E", zorder=3)

    def draw_actor(x, y, label, color="#1E293B"):
        ax.add_patch(plt.Circle((x, y + 0.52), 0.20, facecolor="#E2E8F0", edgecolor=color, lw=1.6, zorder=4))
        ax.plot([x, x], [y + 0.32, y - 0.15], color=color, lw=1.8, zorder=4)
        ax.plot([x - 0.25, x + 0.25], [y + 0.16, y + 0.16], color=color, lw=1.8, zorder=4)
        ax.plot([x, x - 0.20], [y - 0.15, y - 0.48], color=color, lw=1.8, zorder=4)
        ax.plot([x, x + 0.20], [y - 0.15, y - 0.48], color=color, lw=1.8, zorder=4)
        ax.text(x, y - 0.72, label, ha="center", va="top", fontsize=9.2, fontweight="bold", color=color, zorder=4)

    def draw_uc(x, y, text, w=3.2, h=0.58, fc="#ECFEFF", ec="#0369A1"):
        el = Ellipse((x, y), w, h, facecolor=fc, edgecolor=ec, lw=1.25, zorder=3)
        ax.add_patch(el)
        ax.text(x, y, text, ha="center", va="center", fontsize=8.0, color="#0F172A", zorder=4)
        return (x - w / 2, y), (x + w / 2, y)

    draw_actor(1.6, 7.1, "Admin", "#1E40AF")
    draw_actor(1.6, 3.8, "Kasir", "#0F766E")
    draw_actor(14.4, 6.2, "Pelanggan\n(Tanpa Login)", "#6D28D9")
    draw_actor(14.4, 2.7, "Sistem Eksternal\n(WS & AI Mock)", "#9A3412")

    # Kolom kiri (internal)
    u_users = draw_uc(5.8, 8.0, "Kelola User & Peran")
    u_srv = draw_uc(5.8, 7.15, "Kelola Layanan")
    u_rep = draw_uc(5.8, 6.3, "Laporan & Ekspor CSV")
    u_audit = draw_uc(5.8, 5.45, "Audit Log & Simulasi")
    u_login = draw_uc(5.8, 4.6, "Login / Logout (JWT)")
    u_dash = draw_uc(5.8, 3.75, "Lihat Dashboard")
    u_cust = draw_uc(5.8, 2.9, "Kelola Pelanggan")
    u_ord = draw_uc(5.8, 2.05, "Kelola Pesanan & Status")
    u_pay = draw_uc(5.8, 1.25, "Catat Pembayaran")

    # Kolom kanan (publik & real-time/AI)
    u_cat = draw_uc(10.1, 7.2, "Katalog Publik (CSR/SSR)", fc="#F5F3FF", ec="#6D28D9")
    u_track = draw_uc(10.1, 6.0, "Cek Status via Token UUID", fc="#F5F3FF", ec="#6D28D9")
    u_rev = draw_uc(10.1, 4.8, "Beri Ulasan (SELESAI)", fc="#F5F3FF", ec="#6D28D9")
    u_ai = draw_uc(10.1, 3.4, "Evaluasi AI + Retry/Fallback", fc="#FFF7ED", ec="#9A3412")
    u_mon = draw_uc(10.1, 2.1, "Monitoring Real-Time", fc="#FFF7ED", ec="#9A3412")

    # Koneksi Admin
    for uc in (u_users, u_srv, u_rep, u_audit, u_login, u_dash, u_cust, u_ord, u_pay):
        connect(ax, (2.0, 7.1), uc[0], arrow="-", color="#1E40AF", lw=1.0)
    connect(ax, (2.0, 6.8), (u_mon[0][0], u_mon[0][1]), arrow="-", color="#1E40AF", lw=0.8, style="--")

    # Koneksi Kasir
    for uc in (u_login, u_dash, u_cust, u_ord, u_pay):
        connect(ax, (2.0, 3.8), uc[0], arrow="-", color="#0F766E", lw=1.0)
    connect(ax, (2.0, 3.6), (u_mon[0][0], u_mon[0][1]), arrow="-", color="#0F766E", lw=0.8, style="--")

    # Koneksi Pelanggan
    for uc in (u_cat, u_track, u_rev):
        connect(ax, (14.0, 6.2), uc[1], arrow="-", color="#6D28D9", lw=1.15)

    # Koneksi sistem eksternal & include
    connect(ax, (u_rev[0][0] + 1.6, u_rev[0][1] - 0.29), (u_ai[0][0] + 1.6, u_ai[0][1] + 0.29), "<<include>>", style="--", color="#9A3412", lw=0.95, lpos=0.55)
    connect(ax, (u_ai[1][0], u_ai[1][1]), (14.0, 2.95), arrow="-|>", color="#9A3412", lw=1.05)
    connect(ax, (u_mon[1][0], u_mon[1][1]), (14.0, 2.45), arrow="-|>", color="#9A3412", lw=1.05)

    fig.savefig(OUT_DIR / "UseCaseDiagram.png", bbox_inches="tight", pad_inches=0.25)
    plt.close(fig)


if __name__ == "__main__":
    render_erd()
    render_class_diagram()
    render_use_case()
    print("Diagram PNG berhasil dibuat di:", OUT_DIR)

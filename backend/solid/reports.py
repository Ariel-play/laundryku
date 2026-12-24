"""Pemisahan interface laporan dan ekspor sesuai ISP (Materi 2)."""

from abc import ABC, abstractmethod
import csv
from datetime import date
import io
from typing import Any, Optional

from backend.data_access.repository import LaundryRepository


class IReportGenerator(ABC):
    """Interface khusus pembuat data laporan bisnis."""

    @abstractmethod
    def generate_revenue_report(
        self, start_date: Optional[date] = None, end_date: Optional[date] = None
    ) -> dict[str, Any]:
        """Menyusun laporan pendapatan per periode."""

    @abstractmethod
    def generate_top_services_report(self, limit: int = 5) -> list[dict[str, Any]]:
        """Menyusun daftar layanan terlaris."""

    @abstractmethod
    def generate_status_summary(self) -> list[dict[str, Any]]:
        """Menyusun ringkasan jumlah pesanan per status."""


class IDataExporter(ABC):
    """Interface khusus ekspor data ke format file (dipisah agar tidak gemuk)."""

    @abstractmethod
    def export_csv(self, rows: list[dict[str, Any]], headers: list[str]) -> str:
        """Mengubah baris dictionary menjadi string CSV."""


class ReportGenerator(IReportGenerator):
    """Hanya mengimplementasikan IReportGenerator (SRP + ISP)."""

    def __init__(self, repo: LaundryRepository) -> None:
        self.repo = repo

    def generate_revenue_report(
        self, start_date: Optional[date] = None, end_date: Optional[date] = None
    ) -> dict[str, Any]:
        items = self.repo.get_revenue_by_period(start_date, end_date)
        total_revenue = round(sum(row["revenue"] for row in items), 2)
        total_orders = sum(row["total_orders"] for row in items)
        return {
            "start_date": start_date.isoformat() if start_date else None,
            "end_date": end_date.isoformat() if end_date else None,
            "total_orders": total_orders,
            "total_revenue": total_revenue,
            "daily_items": items,
        }

    def generate_top_services_report(self, limit: int = 5) -> list[dict[str, Any]]:
        return self.repo.get_top_services(limit=limit)

    def generate_status_summary(self) -> list[dict[str, Any]]:
        counts = self.repo.get_status_counts()
        ordered_statuses = [
            "DITERIMA",
            "DICUCI",
            "DIKERINGKAN",
            "DISETRIKA",
            "SIAP_DIAMBIL",
            "SELESAI",
            "DIBATALKAN",
        ]
        return [{"status": status, "count": counts.get(status, 0)} for status in ordered_statuses]


class CsvDataExporter(IDataExporter):
    """Hanya mengimplementasikan IDataExporter (SRP + ISP)."""

    def export_csv(self, rows: list[dict[str, Any]], headers: list[str]) -> str:
        buffer = io.StringIO()
        writer = csv.DictWriter(buffer, fieldnames=headers, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            # Cegah formula injection saat dibuka di spreadsheet (awalan =, +, -, @)
            safe_row = {}
            for key in headers:
                val = row.get(key, "")
                text = str(val)
                if text and text[0] in ("=", "+", "-", "@"):
                    text = "'" + text
                safe_row[key] = text
            writer.writerow(safe_row)
        return buffer.getvalue()

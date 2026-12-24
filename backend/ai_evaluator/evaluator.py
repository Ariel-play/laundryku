"""Skema Pydantic, interface IAIEvaluator, dan implementasi AI Evaluator (Materi 7)."""

import re
from abc import ABC, abstractmethod
from typing import Literal

from pydantic import BaseModel, Field


class GradingSummary(BaseModel):
    """Output tervalidasi wajib dari semua evaluator ulasan."""

    grade: Literal["A", "B", "C", "D"]
    similarity_score: float = Field(..., ge=0.0, le=1.0)
    notes: str = Field(..., min_length=3, max_length=500)


class IAIEvaluator(ABC):
    """Interface evaluator ulasan (DIP: tidak terikat library vendor AI tertentu)."""

    evaluator_name: str

    @abstractmethod
    def evaluate(self, comment: str) -> GradingSummary:
        """Mengevaluasi teks ulasan dan mengembalikan GradingSummary tervalidasi."""


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-zA-Z]+", text.lower()))


class MockAIEvaluator(IAIEvaluator):
    """Evaluator simulasi berdasarkan kemiripan kata dengan kriteria layanan baik."""

    evaluator_name = "MockAIEvaluator"
    CRITERIA_KEYWORDS = ("bersih", "wangi", "rapi", "cepat", "ramah")

    def evaluate(self, comment: str) -> GradingSummary:
        tokens = _tokenize(comment)
        matched = [kw for kw in self.CRITERIA_KEYWORDS if kw in tokens]
        score = round(len(matched) / len(self.CRITERIA_KEYWORDS), 2)

        if score >= 0.6:
            grade: Literal["A", "B", "C", "D"] = "A"
            notes = f"Pelayanan dinilai sangat baik. Kata kunci positif: {', '.join(matched)}."
        elif score >= 0.4:
            grade = "B"
            notes = f"Pelayanan dinilai baik. Kata kunci positif: {', '.join(matched)}."
        elif score >= 0.2:
            grade = "C"
            notes = f"Pelayanan cukup baik. Kata kunci terdeteksi: {', '.join(matched)}."
        else:
            grade = "D"
            notes = "Tidak ditemukan kata kunci kriteria utama; perlu tindak lanjut evaluasi."

        # Validasi eksplisit menggunakan Pydantic sebelum hasil dikembalikan
        return GradingSummary.model_validate(
            {"grade": grade, "similarity_score": score, "notes": notes}
        )


class RuleBasedEvaluator(IAIEvaluator):
    """Implementasi kedua (berbasis aturan positif/negatif) untuk uji pergantian DIP."""

    evaluator_name = "RuleBasedEvaluator"
    POSITIVE_WORDS = {"bagus", "puas", "mantap", "bersih", "wangi", "rapi", "cepat", "ramah", "rekomendasi"}
    NEGATIVE_WORDS = {"lambat", "bau", "kusut", "kotor", "rusak", "hilang", "kecewa", "mahal"}

    def evaluate(self, comment: str) -> GradingSummary:
        tokens = _tokenize(comment)
        pos_count = len(tokens & self.POSITIVE_WORDS)
        neg_count = len(tokens & self.NEGATIVE_WORDS)
        raw_score = 0.5 + (pos_count * 0.15) - (neg_count * 0.2)
        score = round(max(0.0, min(1.0, raw_score)), 2)

        if score >= 0.8:
            grade: Literal["A", "B", "C", "D"] = "A"
            notes = f"Aturan mendeteksi ulasan sangat positif (+{pos_count}, -{neg_count})."
        elif score >= 0.6:
            grade = "B"
            notes = f"Aturan mendeteksi ulasan positif (+{pos_count}, -{neg_count})."
        elif score >= 0.4:
            grade = "C"
            notes = f"Aturan mendeteksi ulasan netral (+{pos_count}, -{neg_count})."
        else:
            grade = "D"
            notes = f"Aturan mendeteksi keluhan yang perlu diperhatikan (+{pos_count}, -{neg_count})."

        return GradingSummary.model_validate(
            {"grade": grade, "similarity_score": score, "notes": notes}
        )

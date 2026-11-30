"""Abstract Base Class untuk seluruh strategi penilai jawaban esai singkat."""

from __future__ import annotations

from abc import ABC, abstractmethod

from models.dataclasses import HasilJawaban, Rubrik


class Grader(ABC):
    """Kontrak dasar untuk semua strategi penilaian esai."""

    @abstractmethod
    def nilai(self, jawaban: str, rubrik: Rubrik) -> HasilJawaban:
        """Nilai teks jawaban pengguna terhadap rubrik."""

    @staticmethod
    def petakan_skor_ke_kualitas(skor: float) -> int:
        """Petakan skor numerik (0-100) ke skala kualitas SM-2 (0-5)."""
        if skor >= 90.0:
            return 5
        if skor >= 75.0:
            return 4
        if skor >= 60.0:
            return 3
        if skor >= 40.0:
            return 2
        if skor >= 20.0:
            return 1
        return 0

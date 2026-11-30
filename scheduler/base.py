"""Abstract Base Class untuk strategi penjadwalan ulang kartu belajar."""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from models.deck import Card


class Scheduler(ABC):
    """Kontrak dasar bagi seluruh algoritma penjadwalan kartu."""

    @abstractmethod
    def jadwalkan(
        self,
        card: Card,
        kualitas: int,
        referensi: date | None = None,
    ) -> date:
        """Hitung jadwal ulang dan perbarui state Card secara atomik."""

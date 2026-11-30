from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import date

from models.deck import Card


class Scheduler(ABC):
    @abstractmethod
    def jadwalkan(
        self,
        card: Card,
        kualitas: int,
        referensi: date | None = None,
    ) -> date:
        pass

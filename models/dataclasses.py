"""Immutable data classes (DTO) untuk rubrik, hasil evaluasi, dan log review."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime

from utils.exceptions import (
    EaseFactorTidakValidError,
    InvalidQualityScoreError,
    RubrikTidakValidError,
)

MIN_EASE_FACTOR: float = 1.3


def validasi_kualitas_sm2(kualitas: object) -> int:
    """Memastikan skor kualitas SM-2 adalah bilangan bulat 0..5 (bukan bool)."""
    if isinstance(kualitas, bool) or not isinstance(kualitas, int):
        raise InvalidQualityScoreError(kualitas)
    if not 0 <= kualitas <= 5:
        raise InvalidQualityScoreError(kualitas)
    return kualitas


@dataclass(frozen=True, slots=True)
class KataKunci:
    """Representasi satu konsep/kata kunci berbobot dalam rubrik esai."""

    kata: str
    bobot: float = 1.0

    def __post_init__(self) -> None:
        if not isinstance(self.kata, str) or not self.kata.strip():
            raise RubrikTidakValidError("Kata kunci tidak boleh kosong.")
        if isinstance(self.bobot, bool) or not isinstance(self.bobot, (int, float)):
            raise RubrikTidakValidError("Bobot kata kunci harus berupa angka.")
        if self.bobot <= 0:
            raise RubrikTidakValidError(
                f"Bobot kata kunci '{self.kata}' harus lebih dari 0."
            )
        object.__setattr__(self, "kata", self.kata.strip())
        object.__setattr__(self, "bobot", float(self.bobot))


@dataclass(frozen=True, slots=True)
class Rubrik:
    """Rubrik penilaian soal esai singkat berisi jawaban acuan dan daftar kata kunci."""

    jawaban_acuan: str
    kata_kunci: tuple[KataKunci, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.jawaban_acuan, str) or not self.jawaban_acuan.strip():
            raise RubrikTidakValidError("Jawaban acuan rubrik tidak boleh kosong.")

        # Normalisasi bila pemanggil mengirim list/iterable KataKunci
        kumpulan = tuple(self.kata_kunci)
        if not kumpulan:
            raise RubrikTidakValidError("Rubrik minimal harus memiliki 1 kata kunci.")
        if not all(isinstance(item, KataKunci) for item in kumpulan):
            raise RubrikTidakValidError(
                "Seluruh elemen kata_kunci harus bertipe KataKunci."
            )

        dilihat: set[str] = set()
        for item in kumpulan:
            kunci_norm = item.kata.lower()
            if kunci_norm in dilihat:
                raise RubrikTidakValidError(
                    f"Kata kunci duplikat terdeteksi: '{item.kata}'."
                )
            dilihat.add(kunci_norm)

        object.__setattr__(self, "jawaban_acuan", self.jawaban_acuan.strip())
        object.__setattr__(self, "kata_kunci", kumpulan)

    @property
    def total_bobot(self) -> float:
        """Menghitung total bobot seluruh kata kunci."""
        return sum(item.bobot for item in self.kata_kunci)

    def to_dict(self) -> dict[str, object]:
        """Serialisasi rubrik ke dictionary untuk penyimpanan JSON/SQLite."""
        return {
            "jawaban_acuan": self.jawaban_acuan,
            "kata_kunci": [
                {"kata": item.kata, "bobot": item.bobot} for item in self.kata_kunci
            ],
        }

    @classmethod
    def from_dict(cls, data: dict[str, object]) -> Rubrik:
        """Membentuk objek Rubrik dari dictionary."""
        raw_keywords = data.get("kata_kunci")
        if not isinstance(raw_keywords, list):
            raise RubrikTidakValidError("Format kata_kunci pada data harus berupa list.")
        daftar_kata = tuple(
            KataKunci(kata=str(item["kata"]), bobot=float(item["bobot"]))
            for item in raw_keywords
        )
        return cls(
            jawaban_acuan=str(data.get("jawaban_acuan", "")),
            kata_kunci=daftar_kata,
        )


@dataclass(frozen=True, slots=True)
class HasilJawaban:
    """Hasil evaluasi jawaban pengguna dari soal objektif maupun penilai esai."""

    benar: bool
    skor: float
    kualitas_saran: int
    konsep_tercakup: tuple[str, ...] = ()
    konsep_hilang: tuple[str, ...] = ()
    umpan_balik: str = ""

    def __post_init__(self) -> None:
        if isinstance(self.skor, bool) or not isinstance(self.skor, (int, float)):
            raise ValueError("Skor harus berupa angka.")
        if not 0.0 <= float(self.skor) <= 100.0:
            raise ValueError(f"Skor harus dalam rentang 0-100, diterima: {self.skor}.")
        validasi_kualitas_sm2(self.kualitas_saran)
        object.__setattr__(self, "skor", round(float(self.skor), 2))
        object.__setattr__(self, "konsep_tercakup", tuple(self.konsep_tercakup))
        object.__setattr__(self, "konsep_hilang", tuple(self.konsep_hilang))


@dataclass(frozen=True, slots=True)
class ReviewLog:
    """Catatan historis satu kali sesi review kartu untuk analitik dan SQLite."""

    card_id: str
    kualitas: int
    skor: float
    interval_baru: int
    ease_factor_baru: float
    waktu_review: datetime = field(default_factory=datetime.now)

    def __post_init__(self) -> None:
        if not self.card_id.strip():
            raise ValueError("card_id pada ReviewLog tidak boleh kosong.")
        validasi_kualitas_sm2(self.kualitas)
        if not 0.0 <= float(self.skor) <= 100.0:
            raise ValueError("Skor pada ReviewLog harus berada di rentang 0-100.")
        if self.interval_baru < 0:
            raise ValueError("interval_baru tidak boleh negatif.")
        if self.ease_factor_baru < MIN_EASE_FACTOR:
            raise EaseFactorTidakValidError(self.ease_factor_baru, MIN_EASE_FACTOR)
        object.__setattr__(self, "skor", round(float(self.skor), 2))
        object.__setattr__(self, "ease_factor_baru", round(float(self.ease_factor_baru), 4))

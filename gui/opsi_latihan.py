from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, timedelta

from grader import CombinedGrader, Grader, KeywordGrader, TfidfGrader
from models import Deck, ShortEssay
from scheduler import CramScheduler, SM2Scheduler, Scheduler


@dataclass(frozen=True)
class OpsiLatihan:
    """Pengaturan satu sesi latihan yang dipilih pengguna sebelum kuis dimulai."""

    MODE_TERJADWAL = "Ulangan Terjadwal"
    MODE_ACAK = "Latihan Acak"
    MODE_UJIAN = "Persiapan Ujian"
    SEMUA_MODE = (MODE_TERJADWAL, MODE_ACAK, MODE_UJIAN)

    PENILAI_GABUNGAN = "Gabungan (Rubrik + TF-IDF)"
    PENILAI_KATA_KUNCI = "Kata Kunci Saja"
    PENILAI_TFIDF = "TF-IDF Saja"
    SEMUA_PENILAI = (PENILAI_GABUNGAN, PENILAI_KATA_KUNCI, PENILAI_TFIDF)

    # label tombol -> detik; 0 = tanpa batas waktu
    PILIHAN_WAKTU = {"Tanpa batas": 0, "30 dtk": 30, "60 dtk": 60, "2 mnt": 120}

    mode: str = MODE_TERJADWAL
    batas_waktu_detik: int = 0
    penilai: str = PENILAI_GABUNGAN
    tanggal_ujian: date = field(default_factory=lambda: date.today() + timedelta(days=7))

    def __post_init__(self) -> None:
        if self.mode not in self.SEMUA_MODE:
            raise ValueError(f"Mode latihan tidak dikenal: {self.mode}")
        if self.penilai not in self.SEMUA_PENILAI:
            raise ValueError(f"Penilai tidak dikenal: {self.penilai}")
        if self.batas_waktu_detik < 0:
            raise ValueError("Batas waktu tidak boleh negatif.")

    @property
    def acak(self) -> bool:
        return self.mode != self.MODE_TERJADWAL

    @property
    def semua_kartu(self) -> bool:
        return self.mode != self.MODE_TERJADWAL

    def jumlah_soal(self, deck: Deck) -> int:
        if self.semua_kartu:
            return len(deck)
        return sum(1 for kartu in deck if kartu.is_jatuh_tempo())

    def buat_scheduler(self) -> Scheduler:
        if self.mode == self.MODE_UJIAN:
            return CramScheduler(tanggal_ujian=self.tanggal_ujian, target_tinjauan=3)
        return SM2Scheduler()

    def buat_grader(self, deck: Deck) -> Grader:
        korpus = [
            k.question.rubrik.jawaban_acuan for k in deck if isinstance(k.question, ShortEssay)
        ]
        if self.penilai == self.PENILAI_KATA_KUNCI:
            return KeywordGrader()
        if self.penilai == self.PENILAI_TFIDF:
            return TfidfGrader(korpus_dek=korpus)
        return CombinedGrader(
            bobot_kata_kunci=0.6, bobot_tfidf=0.4, tfidf_grader=TfidfGrader(korpus_dek=korpus)
        )

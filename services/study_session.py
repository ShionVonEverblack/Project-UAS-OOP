"""Layanan orkestrasi sesi latihan harian (integrasi Deck, Grader, dan Scheduler)."""

from __future__ import annotations

from datetime import date

from grader import CombinedGrader, Grader
from models import Card, Deck, HasilJawaban, ReviewLog
from models.dataclasses import validasi_kualitas_sm2
from scheduler import Scheduler
from utils.exceptions import BagBugBagError


class StudySession:
    """Kelola satu sesi latihan prioritas untuk sebuah Deck."""

    def __init__(
        self,
        deck: Deck,
        scheduler: Scheduler,
        grader: Grader | None = None,
        referensi: date | None = None,
    ) -> None:
        if not isinstance(deck, Deck):
            raise TypeError("Parameter deck harus bertipe Deck.")
        if not isinstance(scheduler, Scheduler):
            raise TypeError("Parameter scheduler harus turunan Scheduler.")
        if grader is not None and not isinstance(grader, Grader):
            raise TypeError("Parameter grader harus turunan Grader.")

        self.__deck = deck
        self.__scheduler = scheduler
        self.__grader = grader if grader is not None else CombinedGrader()
        self.__referensi = referensi
        self.__antrean: list[Card] = []
        self.__riwayat_log: list[ReviewLog] = []
        self.__hasil_sesi: list[HasilJawaban] = []
        self.__aktif = False

    @property
    def deck(self) -> Deck:
        return self.__deck

    @property
    def scheduler(self) -> Scheduler:
        return self.__scheduler

    @property
    def grader(self) -> Grader:
        return self.__grader

    @property
    def is_aktif(self) -> bool:
        return self.__aktif

    @property
    def sisa_antrean(self) -> int:
        return len(self.__antrean)

    @property
    def riwayat_log(self) -> list[ReviewLog]:
        """Kembalikan salinan riwayat ReviewLog selama sesi berjalan."""
        return list(self.__riwayat_log)

    def mulai(self) -> list[Card]:
        """Muat antrean kartu jatuh tempo terurut sesuai prioritas dari Deck."""
        self.__antrean = self.__deck.jatuh_tempo(referensi=self.__referensi)
        self.__riwayat_log = []
        self.__hasil_sesi = []
        self.__aktif = True
        return list(self.__antrean)

    def kartu_berikutnya(self) -> Card | None:
        """Lihat kartu teratas pada antrean tanpa mengeluarkannya."""
        return self.__antrean[0] if self.__antrean else None

    def jawab(
        self,
        jawaban: str,
        kualitas_override: int | None = None,
    ) -> tuple[HasilJawaban, ReviewLog]:
        """Evaluasi jawaban kartu saat ini dan perbarui jadwalnya."""
        if not self.__aktif:
            raise BagBugBagError(
                "Sesi belajar belum dimulai. Panggil mulai() terlebih dahulu."
            )
        if not self.__antrean:
            raise BagBugBagError("Tidak ada kartu tersisa di antrean sesi belajar.")

        kartu = self.__antrean[0]
        hasil = kartu.question.periksa(jawaban, grader=self.__grader)
        kualitas = (
            validasi_kualitas_sm2(kualitas_override)
            if kualitas_override is not None
            else hasil.kualitas_saran
        )

        self.__scheduler.jadwalkan(kartu, kualitas, referensi=self.__referensi)
        self.__antrean.pop(0)

        log = ReviewLog(
            card_id=kartu.card_id,
            kualitas=kualitas,
            skor=hasil.skor,
            interval_baru=kartu.interval,
            ease_factor_baru=kartu.ease_factor,
        )
        self.__hasil_sesi.append(hasil)
        self.__riwayat_log.append(log)
        if not self.__antrean:
            self.__aktif = False
        return hasil, log

    def selesai(self) -> dict[str, object]:
        """Tutup sesi dan kembalikan ringkasan performa latihan."""
        self.__aktif = False
        total_dijawab = len(self.__hasil_sesi)
        total_benar = sum(1 for hasil in self.__hasil_sesi if hasil.benar)
        akurasi = (
            round((total_benar / total_dijawab) * 100.0, 2)
            if total_dijawab
            else 0.0
        )
        rata_skor = (
            round(sum(hasil.skor for hasil in self.__hasil_sesi) / total_dijawab, 2)
            if total_dijawab
            else 0.0
        )
        return {
            "deck_id": self.__deck.deck_id,
            "nama_deck": self.__deck.nama,
            "total_dijawab": total_dijawab,
            "total_benar": total_benar,
            "akurasi": akurasi,
            "rata_rata_skor": rata_skor,
            "sisa_antrean": len(self.__antrean),
            "riwayat_log": list(self.__riwayat_log),
        }

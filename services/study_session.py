from __future__ import annotations

import random
from datetime import date

from grader import CombinedGrader, Grader
from models import Card, Deck, HasilJawaban, ReviewLog
from models.dataclasses import validasi_kualitas_sm2
from scheduler import Scheduler
from utils.exceptions import BagBugBagError, DeckKosongError


class StudySession:
    def __init__(
        self,
        deck: Deck,
        scheduler: Scheduler,
        grader: Grader | None = None,
        referensi: date | None = None,
        *,
        acak: bool = False,
        semua_kartu: bool = False,
        rng: random.Random | None = None,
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
        self.__acak = acak
        # semua_kartu=True: latihan bebas, tidak hanya kartu yang jatuh tempo
        self.__semua_kartu = semua_kartu
        self.__rng = rng if rng is not None else random.Random()
        self.__total_soal = 0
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
        return list(self.__riwayat_log)

    @property
    def total_soal(self) -> int:
        return self.__total_soal

    @property
    def nomor_soal(self) -> int:
        return self.__total_soal - len(self.__antrean) + 1

    def mulai(self) -> list[Card]:
        if self.__semua_kartu:
            if len(self.__deck) == 0:
                raise DeckKosongError(self.__deck.nama)
            self.__antrean = sorted(self.__deck.daftar_kartu())
        else:
            self.__antrean = self.__deck.jatuh_tempo(referensi=self.__referensi)
        if self.__acak:
            self.__rng.shuffle(self.__antrean)
        self.__total_soal = len(self.__antrean)
        self.__riwayat_log = []
        self.__hasil_sesi = []
        self.__aktif = True
        return list(self.__antrean)

    def kartu_berikutnya(self) -> Card | None:
        return self.__antrean[0] if self.__antrean else None

    def jawab(
        self,
        jawaban: str,
        kualitas_override: int | None = None,
    ) -> tuple[HasilJawaban, ReviewLog]:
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
        return self._catat_hasil(kartu, hasil, kualitas)

    def waktu_habis(self) -> tuple[HasilJawaban, ReviewLog]:
        """Catat kartu aktif sebagai gagal (kualitas 0) karena batas waktu habis."""
        if not self.__aktif or not self.__antrean:
            raise BagBugBagError("Tidak ada kartu aktif untuk dicatat.")
        hasil = HasilJawaban(
            benar=False,
            skor=0.0,
            kualitas_saran=0,
            umpan_balik="Waktu habis sebelum jawaban dikirim. Kartu ini akan diulang besok.",
        )
        return self._catat_hasil(self.__antrean[0], hasil, 0)

    def _catat_hasil(
        self, kartu: Card, hasil: HasilJawaban, kualitas: int
    ) -> tuple[HasilJawaban, ReviewLog]:
        self.__scheduler.jadwalkan(kartu, kualitas, referensi=self.__referensi)
        # keluarkan kartu dari antrean setelah berhasil dijadwalkan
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
            "total_soal": self.__total_soal,
            "total_benar": total_benar,
            "akurasi": akurasi,
            "rata_rata_skor": rata_skor,
            "sisa_antrean": len(self.__antrean),
            "riwayat_log": list(self.__riwayat_log),
        }

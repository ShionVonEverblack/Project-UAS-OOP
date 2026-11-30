"""Implementasi konkret Scheduler: SuperMemo SM-2 dan Cram Mode."""

from __future__ import annotations

import math
from datetime import date, timedelta

from models.dataclasses import MIN_EASE_FACTOR, validasi_kualitas_sm2
from models.deck import Card
from scheduler.base import Scheduler


class SM2Scheduler(Scheduler):
    """Implementasi algoritma spaced repetition SuperMemo SM-2."""

    def hitung_parameter_sm2(
        self,
        card: Card,
        kualitas: int,
    ) -> tuple[int, int, float]:
        """Hitung interval, jumlah pengulangan, dan EF baru tanpa mutasi objek."""
        q = validasi_kualitas_sm2(kualitas)
        if q < 3:
            return 1, 0, card.ease_factor

        if card.repetitions == 0:
            interval_baru = 1
        elif card.repetitions == 1:
            interval_baru = 6
        else:
            interval_baru = math.ceil(card.interval * card.ease_factor)

        repetitions_baru = card.repetitions + 1
        delta_ef = 0.1 - (5 - q) * (0.08 + (5 - q) * 0.02)
        ef_baru = max(MIN_EASE_FACTOR, round(card.ease_factor + delta_ef, 4))
        return interval_baru, repetitions_baru, ef_baru

    def jadwalkan(
        self,
        card: Card,
        kualitas: int,
        referensi: date | None = None,
    ) -> date:
        if not isinstance(card, Card):
            raise TypeError("Parameter card harus bertipe Card.")

        hari_ini = referensi if referensi is not None else date.today()
        q = validasi_kualitas_sm2(kualitas)
        interval_baru, repetitions_baru, ef_baru = self.hitung_parameter_sm2(card, q)
        due_date_baru = hari_ini + timedelta(days=interval_baru)
        card.terapkan_jadwal(
            interval=interval_baru,
            repetitions=repetitions_baru,
            ease_factor=ef_baru,
            due_date=due_date_baru,
            berhasil=q >= 3,
        )
        return due_date_baru


class CramScheduler(SM2Scheduler):
    """Strategi pemampatan jadwal belajar menjelang tanggal ujian."""

    def __init__(self, tanggal_ujian: date, target_tinjauan: int = 3) -> None:
        if not isinstance(tanggal_ujian, date):
            raise TypeError("tanggal_ujian harus bertipe datetime.date.")
        if isinstance(target_tinjauan, bool) or not isinstance(target_tinjauan, int):
            raise ValueError("target_tinjauan harus bilangan bulat positif.")
        if target_tinjauan < 1:
            raise ValueError("target_tinjauan minimal bernilai 1.")

        self.__tanggal_ujian = tanggal_ujian
        self.__target_tinjauan = target_tinjauan

    @property
    def tanggal_ujian(self) -> date:
        return self.__tanggal_ujian

    @property
    def target_tinjauan(self) -> int:
        return self.__target_tinjauan

    def jadwalkan(
        self,
        card: Card,
        kualitas: int,
        referensi: date | None = None,
    ) -> date:
        if not isinstance(card, Card):
            raise TypeError("Parameter card harus bertipe Card.")

        hari_ini = referensi if referensi is not None else date.today()
        q = validasi_kualitas_sm2(kualitas)
        interval_sm2, repetitions_baru, ef_baru = self.hitung_parameter_sm2(card, q)
        sisa_hari = (self.__tanggal_ujian - hari_ini).days
        if q < 3 or sisa_hari <= 1:
            interval_cram = 1
        else:
            batas_maks = max(1, sisa_hari // self.__target_tinjauan)
            interval_cram = min(interval_sm2, batas_maks)

        due_date_baru = hari_ini + timedelta(days=interval_cram)
        card.terapkan_jadwal(
            interval=interval_cram,
            repetitions=repetitions_baru,
            ease_factor=ef_baru,
            due_date=due_date_baru,
            berhasil=q >= 3,
        )
        return due_date_baru

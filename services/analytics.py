"""Layanan analitik progres belajar dan ekspor laporan dari Repository SQLite."""

from __future__ import annotations

from datetime import date
from pathlib import Path

from models import Card
from storage.repository import Repository
from utils.file_handler import (
    ekspor_ringkasan_json,
    ekspor_riwayat_csv,
)


class AnalyticsService:
    """Menghitung metrik retensi, akurasi, kartu tersulit, dan mengekspor laporan."""

    def __init__(self, repository: Repository) -> None:
        if not isinstance(repository, Repository):
            raise TypeError("AnalyticsService membutuhkan objek Repository.")
        self.__repository = repository

    def akurasi_deck(self, deck_id: str) -> float:
        """Menghitung persentase review berhasil (kualitas >= 3) pada satu Deck."""
        riwayat = self.__repository.ambil_riwayat(deck_id=deck_id)
        if not riwayat:
            return 0.0
        berhasil = sum(1 for item in riwayat if item.kualitas >= 3)
        return round((berhasil / len(riwayat)) * 100.0, 2)

    def rata_rata_skor(self, deck_id: str | None = None) -> float:
        """Menghitung rata-rata skor (0-100) dari seluruh riwayat atau per Deck."""
        riwayat = self.__repository.ambil_riwayat(deck_id=deck_id)
        if not riwayat:
            return 0.0
        return round(sum(item.skor for item in riwayat) / len(riwayat), 2)

    def kartu_tersulit(self, deck_id: str, batas: int = 5) -> list[Card]:
        """Mengembalikan daftar kartu dengan tingkat kesalahan tertinggi dan EF terendah."""
        if batas < 1:
            return []
        deck = self.__repository.muat_deck(deck_id)
        if deck is None:
            return []
        terurut = sorted(
            deck.daftar_kartu(),
            key=lambda k: (-k.tingkat_kesalahan, k.ease_factor, k.due_date),
        )
        return terurut[:batas]

    def ringkasan_performa(self, referensi: date | None = None) -> dict[str, object]:
        """Menyusun rekap menyeluruh lintas Deck untuk dashboard dan ekspor JSON."""
        hari_ini = referensi if referensi is not None else date.today()
        daftar_deck = self.__repository.muat_semua_deck()
        semua_riwayat = self.__repository.ambil_riwayat()

        rincian_deck: list[dict[str, object]] = []
        total_kartu = 0
        total_jatuh_tempo = 0

        for deck in daftar_deck:
            jumlah_kartu = len(deck)
            jumlah_due = sum(1 for k in deck if k.is_jatuh_tempo(hari_ini))
            total_kartu += jumlah_kartu
            total_jatuh_tempo += jumlah_due
            rincian_deck.append(
                {
                    "deck_id": deck.deck_id,
                    "nama": deck.nama,
                    "jumlah_kartu": jumlah_kartu,
                    "jatuh_tempo": jumlah_due,
                    "akurasi": self.akurasi_deck(deck.deck_id),
                    "rata_rata_skor": self.rata_rata_skor(deck.deck_id),
                }
            )

        berhasil_global = sum(1 for item in semua_riwayat if item.kualitas >= 3)
        akurasi_global = (
            round((berhasil_global / len(semua_riwayat)) * 100.0, 2)
            if semua_riwayat
            else 0.0
        )

        return {
            "tanggal_rekap": hari_ini.isoformat(),
            "total_deck": len(daftar_deck),
            "total_kartu": total_kartu,
            "total_jatuh_tempo": total_jatuh_tempo,
            "total_review": len(semua_riwayat),
            "akurasi_global": akurasi_global,
            "rata_rata_skor_global": self.rata_rata_skor(),
            "rincian_deck": rincian_deck,
        }

    def ekspor_laporan(
        self,
        path_tujuan: str | Path,
        *,
        format_ekspor: str = "csv",
        deck_id: str | None = None,
    ) -> Path:
        """Mengekspor riwayat ke CSV atau ringkasan performa ke JSON."""
        fmt = format_ekspor.strip().lower()
        if fmt == "csv":
            riwayat = self.__repository.ambil_riwayat(deck_id=deck_id)
            return ekspor_riwayat_csv(riwayat, path_tujuan)
        if fmt == "json":
            return ekspor_ringkasan_json(self.ringkasan_performa(), path_tujuan)
        raise ValueError(f"Format ekspor tidak didukung: '{format_ekspor}'. Gunakan 'csv' atau 'json'.")
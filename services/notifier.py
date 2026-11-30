"""Hierarki Notifier (ABC) dan ReminderService untuk pengingat jadwal belajar harian."""

from __future__ import annotations

import json
import os
from abc import ABC, abstractmethod
from datetime import date
from urllib import error as url_error
from urllib import request as url_request

from storage.repository import Repository
from utils.exceptions import BagBugBagError


class Notifier(ABC):
    """Abstract Base Class untuk berbagai kanal pengiriman pengingat belajar."""

    @abstractmethod
    def kirim(self, pesan: str) -> bool:
        """Mengirim pesan pengingat melalui kanal tertentu."""


class ConsoleNotifier(Notifier):
    """Kanal pengingat lokal (offline) yang menampilkan pesan dan menyimpan riwayatnya."""

    def __init__(self, cetak_ke_layar: bool = True) -> None:
        self.__cetak_ke_layar = cetak_ke_layar
        self.__riwayat_pesan: list[str] = []

    @property
    def riwayat_pesan(self) -> list[str]:
        return list(self.__riwayat_pesan)

    def kirim(self, pesan: str) -> bool:
        teks = pesan.strip()
        if not teks:
            return False
        self.__riwayat_pesan.append(teks)
        if self.__cetak_ke_layar:
            print(f"\n[PENGINGAT BAGBUGBAG]\n{teks}\n")
        return True


class WhatsAppNotifier(Notifier):
    """Kanal pengingat WhatsApp berbasis HTTP API (membaca token dari environment/.env)."""

    def __init__(
        self,
        nomor_tujuan: str | None = None,
        endpoint_url: str | None = None,
        api_token: str | None = None,
        timeout_detik: float = 5.0,
    ) -> None:
        self.__nomor_tujuan = nomor_tujuan or os.getenv("BAGBUGBAG_WA_TARGET", "")
        self.__endpoint_url = endpoint_url or os.getenv("BAGBUGBAG_WA_ENDPOINT", "")
        self.__api_token = api_token or os.getenv("BAGBUGBAG_WA_TOKEN", "")
        self.__timeout_detik = float(timeout_detik)

    @property
    def is_terkonfigurasi(self) -> bool:
        return bool(
            self.__nomor_tujuan.strip()
            and self.__endpoint_url.strip()
            and self.__api_token.strip()
        )

    def kirim(self, pesan: str) -> bool:
        if not self.is_terkonfigurasi:
            raise BagBugBagError(
                "Konfigurasi WhatsApp API (BAGBUGBAG_WA_TARGET/ENDPOINT/TOKEN) belum diatur."
            )

        payload = json.dumps(
            {"to": self.__nomor_tujuan, "message": pesan.strip()}
        ).encode("utf-8")
        req = url_request.Request(
            self.__endpoint_url,
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.__api_token}",
            },
            method="POST",
        )
        try:
            with url_request.urlopen(req, timeout=self.__timeout_detik) as resp:
                return 200 <= int(resp.status) < 300
        except (url_error.URLError, TimeoutError) as err:
            raise BagBugBagError(f"Gagal mengirim pengingat WhatsApp: {err}") from err


class ReminderService:
    """Memeriksa kartu jatuh tempo dari Repository dan mengirim pengingat via Notifier."""

    def __init__(
        self,
        repository: Repository,
        notifier: Notifier,
        *,
        fallback_notifier: Notifier | None = None,
        jam_kirim: str = "08:00",
    ) -> None:
        if not isinstance(repository, Repository):
            raise TypeError("ReminderService membutuhkan objek Repository.")
        if not isinstance(notifier, Notifier):
            raise TypeError("Parameter notifier harus turunan Notifier.")
        if fallback_notifier is not None and not isinstance(fallback_notifier, Notifier):
            raise TypeError("Parameter fallback_notifier harus turunan Notifier.")

        self.__repository = repository
        self.__notifier = notifier
        self.__fallback_notifier = fallback_notifier
        self.__jam_kirim = jam_kirim

    @property
    def jam_kirim(self) -> str:
        return self.__jam_kirim

    def susun_pesan_harian(self, referensi: date | None = None) -> str:
        """Menyusun ringkasan jumlah kartu jatuh tempo di seluruh Deck."""
        hari_ini = referensi if referensi is not None else date.today()
        daftar_deck = self.__repository.muat_semua_deck()

        baris_due: list[str] = []
        total_due = 0
        for deck in daftar_deck:
            jumlah_due = sum(1 for kartu in deck if kartu.is_jatuh_tempo(hari_ini))
            if jumlah_due > 0:
                total_due += jumlah_due
                baris_due.append(f"- {deck.nama}: {jumlah_due} kartu jatuh tempo")

        if total_due == 0:
            return f"Mantap! Tidak ada kartu jatuh tempo untuk tanggal {hari_ini.isoformat()}."

        daftar_teks = "\n".join(baris_due)
        return (
            f"Jadwal Belajar Harian ({hari_ini.isoformat()} | {self.__jam_kirim})\n"
            f"Total {total_due} kartu siap ditinjau:\n{daftar_teks}"
        )

    def kirim_pengingat(self, referensi: date | None = None) -> tuple[bool, str]:
        """Mengirim pengingat lewat Notifier utama, dengan fallback otomatis bila gagal."""
        pesan = self.susun_pesan_harian(referensi=referensi)
        try:
            berhasil = self.__notifier.kirim(pesan)
            return berhasil, self.__notifier.__class__.__name__
        except BagBugBagError:
            if self.__fallback_notifier is not None:
                berhasil = self.__fallback_notifier.kirim(pesan)
                return berhasil, f"{self.__fallback_notifier.__class__.__name__} (fallback)"
            raise
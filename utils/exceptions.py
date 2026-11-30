"""Hierarki custom exception domain untuk aplikasi BagBugBag."""

from __future__ import annotations


class BagBugBagError(Exception):
    """Base exception untuk seluruh error domain aplikasi BagBugBag."""


class DeckKosongError(BagBugBagError):
    """Muncul saat sesi belajar atau pengambilan kartu dijalankan pada deck kosong."""

    def __init__(self, nama_deck: str) -> None:
        self.nama_deck = nama_deck
        super().__init__(f"Deck '{nama_deck}' masih kosong dan belum memiliki kartu.")


class KartuTidakDitemukanError(BagBugBagError):
    """Muncul saat ID kartu tidak ditemukan di dalam deck."""

    def __init__(self, card_id: str) -> None:
        self.card_id = card_id
        super().__init__(f"Kartu dengan ID '{card_id}' tidak ditemukan.")


class RubrikTidakValidError(BagBugBagError):
    """Muncul saat konfigurasi kata kunci atau rubrik esai tidak valid."""

    def __init__(self, alasan: str) -> None:
        self.alasan = alasan
        super().__init__(f"Rubrik tidak valid: {alasan}")


class SoalTidakValidError(BagBugBagError):
    """Muncul saat data pembuatan soal atau format jawaban tidak valid."""

    def __init__(self, alasan: str) -> None:
        self.alasan = alasan
        super().__init__(f"Soal/jawaban tidak valid: {alasan}")


class InvalidQualityScoreError(BagBugBagError):
    """Muncul saat skor kualitas SM-2 berada di luar rentang bilangan bulat 0..5."""

    def __init__(self, kualitas: object) -> None:
        self.kualitas = kualitas
        super().__init__(
            f"Skor kualitas SM-2 harus bilangan bulat 0-5, diterima: {kualitas!r}."
        )


class EaseFactorTidakValidError(BagBugBagError):
    """Muncul saat ease_factor diatur di bawah batas minimum SM-2 (1.3)."""

    def __init__(self, nilai: float, batas_min: float = 1.3) -> None:
        self.nilai = nilai
        self.batas_min = batas_min
        super().__init__(
            f"Ease factor ({nilai}) tidak boleh kurang dari batas minimum {batas_min}."
        )


class DatabaseError(BagBugBagError):
    """Muncul saat operasi penyimpanan atau pembacaan SQLite gagal."""

    def __init__(self, operasi: str, detail: str = "") -> None:
        self.operasi = operasi
        self.detail = detail
        pesan = f"Operasi database '{operasi}' gagal."
        if detail:
            pesan = f"{pesan} Detail: {detail}"
        super().__init__(pesan)

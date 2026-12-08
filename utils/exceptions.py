from __future__ import annotations


class BagBugBagError(Exception):
    pass


class DeckKosongError(BagBugBagError):
    def __init__(self, nama_deck: str) -> None:
        self.nama_deck = nama_deck
        super().__init__(f"Deck '{nama_deck}' masih kosong dan belum memiliki kartu.")


class KartuTidakDitemukanError(BagBugBagError):
    def __init__(self, card_id: str) -> None:
        self.card_id = card_id
        super().__init__(f"Kartu dengan ID '{card_id}' tidak ditemukan.")


class RubrikTidakValidError(BagBugBagError):
    def __init__(self, alasan: str) -> None:
        self.alasan = alasan
        super().__init__(f"Rubrik tidak valid: {alasan}")


class SoalTidakValidError(BagBugBagError):
    def __init__(self, alasan: str) -> None:
        self.alasan = alasan
        super().__init__(f"Soal/jawaban tidak valid: {alasan}")


class InvalidQualityScoreError(BagBugBagError):
    def __init__(self, kualitas: object) -> None:
        self.kualitas = kualitas
        super().__init__(
            f"Skor kualitas SM-2 harus bilangan bulat 0-5, diterima: {kualitas!r}."
        )


class EaseFactorTidakValidError(BagBugBagError):
    def __init__(self, nilai: float, batas_min: float = 1.3) -> None:
        self.nilai = nilai
        self.batas_min = batas_min
        super().__init__(
            f"Ease factor ({nilai}) tidak boleh kurang dari batas minimum {batas_min}."
        )


class DatabaseError(BagBugBagError):
    def __init__(self, operasi: str, detail: str = "") -> None:
        self.operasi = operasi
        self.detail = detail
        pesan = f"Operasi database '{operasi}' gagal."
        if detail:
            pesan = f"{pesan} Detail: {detail}"
        super().__init__(pesan)

class DataPenggunaTidakValidError(BagBugBagError):
    def __init__(self, alasan: str) -> None:
        self.alasan = alasan
        super().__init__(alasan)


class AutentikasiGagalError(BagBugBagError):
    def __init__(self) -> None:
        super().__init__("Username atau password salah.")


class UsernameSudahDipakaiError(BagBugBagError):
    def __init__(self, username: str) -> None:
        self.username = username
        super().__init__(f"Username '{username}' sudah dipakai. Pilih username lain.")

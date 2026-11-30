"""Class Card (status SM-2 terenkapsulasi) dan Deck (komposisi kumpulan Card)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import date
from uuid import uuid4

from models.dataclasses import MIN_EASE_FACTOR
from models.question import Question
from utils.exceptions import (
    DeckKosongError,
    EaseFactorTidakValidError,
    KartuTidakDitemukanError,
    SoalTidakValidError,
)


class Card:
    """Membungkus satu Question bersama state penjadwalan SM-2 dan statistik salah."""

    DEFAULT_EASE_FACTOR: float = 2.5

    def __init__(
        self,
        question: Question,
        card_id: str | None = None,
        ease_factor: float = DEFAULT_EASE_FACTOR,
        interval: int = 0,
        repetitions: int = 0,
        due_date: date | None = None,
        total_reviews: int = 0,
        total_salah: int = 0,
    ) -> None:
        if not isinstance(question, Question):
            raise SoalTidakValidError("Card wajib menerima objek turunan Question.")
        if interval < 0 or repetitions < 0:
            raise ValueError("interval dan repetitions tidak boleh negatif.")
        if total_reviews < 0 or total_salah < 0 or total_salah > total_reviews:
            raise ValueError("Statistik total_reviews/total_salah tidak valid.")

        self.__card_id = card_id.strip() if card_id else uuid4().hex[:8]
        self.__question = question
        self.__ease_factor: float = self.DEFAULT_EASE_FACTOR
        self.ease_factor = ease_factor  # Validasi minimal 1.3 via setter
        self.__interval: int = interval
        self.__repetitions: int = repetitions
        self.__due_date: date = due_date if due_date is not None else date.today()
        self.__total_reviews: int = total_reviews
        self.__total_salah: int = total_salah

    @property
    def card_id(self) -> str:
        return self.__card_id

    @property
    def question(self) -> Question:
        return self.__question

    @property
    def ease_factor(self) -> float:
        """Nilai ease factor SM-2 (selalu dijaga >= 1.3)."""
        return self.__ease_factor

    @ease_factor.setter
    def ease_factor(self, nilai: float) -> None:
        if isinstance(nilai, bool) or not isinstance(nilai, (int, float)):
            raise EaseFactorTidakValidError(float("nan"), MIN_EASE_FACTOR)
        nilai_float = float(nilai)
        if nilai_float < MIN_EASE_FACTOR:
            raise EaseFactorTidakValidError(nilai_float, MIN_EASE_FACTOR)
        self.__ease_factor = round(nilai_float, 4)

    @property
    def interval(self) -> int:
        return self.__interval

    @property
    def repetitions(self) -> int:
        return self.__repetitions

    @property
    def due_date(self) -> date:
        return self.__due_date

    @property
    def total_reviews(self) -> int:
        return self.__total_reviews

    @property
    def total_salah(self) -> int:
        return self.__total_salah

    @property
    def tingkat_kesalahan(self) -> float:
        """Rasio kesalahan review kartu (0.0 sampai 1.0)."""
        if self.__total_reviews == 0:
            return 0.0
        return round(self.__total_salah / self.__total_reviews, 4)

    def is_jatuh_tempo(self, referensi: date | None = None) -> bool:
        """Mengecek apakah kartu sudah waktunya diulang pada tanggal referensi."""
        hari_ini = referensi if referensi is not None else date.today()
        return self.__due_date <= hari_ini

    def terapkan_jadwal(
        self,
        *,
        interval: int,
        repetitions: int,
        ease_factor: float,
        due_date: date,
        berhasil: bool,
    ) -> None:
        """Memperbarui state SM-2 secara atomik (validasi sebelum mutasi state).

        Method ini dipanggil oleh Scheduler / StudySession (Anggota 2) setelah review.
        """
        # Validasi seluruh argumen lebih dulu agar state tidak rusak jika terjadi error
        if interval < 0:
            raise ValueError("Interval baru tidak boleh negatif.")
        if repetitions < 0:
            raise ValueError("Repetitions baru tidak boleh negatif.")
        if ease_factor < MIN_EASE_FACTOR:
            raise EaseFactorTidakValidError(ease_factor, MIN_EASE_FACTOR)
        if not isinstance(due_date, date):
            raise TypeError("due_date harus bertipe datetime.date.")

        # Mutasi state hanya dijalankan bila seluruh validasi lolos
        self.__interval = interval
        self.__repetitions = repetitions
        self.__ease_factor = round(float(ease_factor), 4)
        self.__due_date = due_date
        self.__total_reviews += 1
        if not berhasil:
            self.__total_salah += 1

    def __lt__(self, other: object) -> bool:
        """Operator overloading untuk pengurutan prioritas sesi belajar.

        Prioritas lebih tinggi (muncul lebih awal saat di-sort):
        1. Tingkat kesalahan lebih tinggi.
        2. Tanggal jatuh tempo (due_date) lebih awal.
        3. Ease factor lebih rendah (materi lebih sulit).
        """
        if not isinstance(other, Card):
            return NotImplemented
        kunci_self = (-self.tingkat_kesalahan, self.__due_date, self.__ease_factor)
        kunci_other = (-other.tingkat_kesalahan, other.__due_date, other.__ease_factor)
        return kunci_self < kunci_other

    def __repr__(self) -> str:
        return (
            f"Card(card_id={self.__card_id!r}, ef={self.__ease_factor}, "
            f"interval={self.__interval}, due={self.__due_date.isoformat()})"
        )

    def __str__(self) -> str:
        return (
            f"Kartu {self.__card_id} | {self.__question} | "
            f"Due: {self.__due_date.isoformat()} | EF: {self.__ease_factor:.2f}"
        )


class Deck:
    """Wadah kumpulan Card untuk satu mata kuliah/topik (relasi Composition)."""

    def __init__(
        self,
        nama: str,
        deskripsi: str = "",
        deck_id: str | None = None,
    ) -> None:
        if not isinstance(nama, str) or not nama.strip():
            raise ValueError("Nama deck tidak boleh kosong.")
        self.__deck_id = deck_id.strip() if deck_id else uuid4().hex[:8]
        self.__nama = nama.strip()
        self.__deskripsi = deskripsi.strip()
        self.__kartu: dict[str, Card] = {}

    @property
    def deck_id(self) -> str:
        return self.__deck_id

    @property
    def nama(self) -> str:
        return self.__nama

    @nama.setter
    def nama(self, nilai: str) -> None:
        if not isinstance(nilai, str) or not nilai.strip():
            raise ValueError("Nama deck tidak boleh kosong.")
        self.__nama = nilai.strip()

    @property
    def deskripsi(self) -> str:
        return self.__deskripsi

    @deskripsi.setter
    def deskripsi(self, nilai: str) -> None:
        self.__deskripsi = nilai.strip()

    def tambah_soal(self, question: Question, card_id: str | None = None) -> Card:
        """Membuat Card baru di dalam Deck (Composition) dan mengembalikannya."""
        kartu = Card(question=question, card_id=card_id)
        self.tambah_kartu(kartu)
        return kartu

    def tambah_kartu(self, kartu: Card) -> None:
        """Menambahkan objek Card ke dalam Deck (digunakan juga saat muat dari SQLite)."""
        if not isinstance(kartu, Card):
            raise TypeError("Objek yang ditambahkan ke Deck harus bertipe Card.")
        if kartu.card_id in self.__kartu:
            raise ValueError(f"Kartu dengan ID '{kartu.card_id}' sudah ada di deck.")
        self.__kartu[kartu.card_id] = kartu

    def ambil_kartu(self, card_id: str) -> Card:
        """Mengambil kartu berdasarkan ID menggunakan pola EAFP dan exception chaining."""
        try:
            return self.__kartu[card_id]
        except KeyError as err:
            raise KartuTidakDitemukanError(card_id) from err

    def hapus_kartu(self, card_id: str) -> Card:
        """Menghapus dan mengembalikan kartu berdasarkan ID menggunakan pola EAFP."""
        try:
            return self.__kartu.pop(card_id)
        except KeyError as err:
            raise KartuTidakDitemukanError(card_id) from err

    def daftar_kartu(self) -> list[Card]:
        """Mengembalikan salinan list seluruh kartu dalam deck."""
        return list(self.__kartu.values())

    def jatuh_tempo(self, referensi: date | None = None) -> list[Card]:
        """Mengembalikan daftar kartu jatuh tempo terurut sesuai prioritas (Card.__lt__)."""
        if not self.__kartu:
            raise DeckKosongError(self.__nama)
        kartu_due = [
            kartu for kartu in self.__kartu.values() if kartu.is_jatuh_tempo(referensi)
        ]
        return sorted(kartu_due)

    def __len__(self) -> int:
        return len(self.__kartu)

    def __iter__(self) -> Iterator[Card]:
        return iter(self.__kartu.values())

    def __contains__(self, item: object) -> bool:
        if isinstance(item, Card):
            return item.card_id in self.__kartu
        if isinstance(item, str):
            return item in self.__kartu
        return False

    def __repr__(self) -> str:
        return f"Deck(deck_id={self.__deck_id!r}, nama={self.__nama!r}, jumlah={len(self)})"

    def __str__(self) -> str:
        return f"Deck '{self.__nama}' ({len(self)} kartu)"

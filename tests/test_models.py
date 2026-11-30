"""Unit test untuk package models dan utils.exceptions (Tugas Anggota 1)."""

from __future__ import annotations

import dataclasses
import unittest
from datetime import date, timedelta

from models import (
    Card,
    Deck,
    HasilJawaban,
    KataKunci,
    MultipleChoice,
    Question,
    ReviewLog,
    Rubrik,
    ShortEssay,
    TrueFalse,
)
from utils.exceptions import (
    DeckKosongError,
    EaseFactorTidakValidError,
    InvalidQualityScoreError,
    KartuTidakDitemukanError,
    RubrikTidakValidError,
    SoalTidakValidError,
)


class DummyGrader:
    """Mock grader sederhana untuk menguji injeksi polimorfik ShortEssay."""

    def nilai(self, jawaban: str, rubrik: Rubrik) -> HasilJawaban:
        return HasilJawaban(
            benar=True,
            skor=88.5,
            kualitas_saran=4,
            konsep_tercakup=(rubrik.kata_kunci[0].kata,),
            konsep_hilang=(),
            umpan_balik=f"Dinilai DummyGrader untuk: {jawaban}",
        )


class TestDataClasses(unittest.TestCase):
    def test_kata_kunci_frozen_dan_validasi(self) -> None:
        kk = KataKunci("  enkapsulasi ", 0.5)
        self.assertEqual(kk.kata, "enkapsulasi")
        self.assertEqual(kk.bobot, 0.5)

        with self.assertRaises(dataclasses.FrozenInstanceError):
            kk.bobot = 2.0  # type: ignore[misc]

        with self.assertRaises(RubrikTidakValidError):
            KataKunci("   ", 1.0)
        with self.assertRaises(RubrikTidakValidError):
            KataKunci("polimorfisme", 0.0)

    def test_rubrik_duplikat_dan_total_bobot(self) -> None:
        rubrik = Rubrik(
            jawaban_acuan="Enkapsulasi menyembunyikan data dan menyediakan getter setter.",
            kata_kunci=(KataKunci("menyembunyikan data", 0.6), KataKunci("setter", 0.4)),
        )
        self.assertAlmostEqual(rubrik.total_bobot, 1.0)

        with self.assertRaises(RubrikTidakValidError):
            Rubrik(
                jawaban_acuan="Contoh",
                kata_kunci=(KataKunci("OOP", 1.0), KataKunci("oop", 2.0)),
            )

    def test_review_log_tolak_kualitas_dan_bool(self) -> None:
        with self.assertRaises(InvalidQualityScoreError):
            ReviewLog("c1", 6, 90.0, 6, 2.5)
        with self.assertRaises(InvalidQualityScoreError):
            ReviewLog("c1", True, 90.0, 6, 2.5)  # type: ignore[arg-type]


class TestQuestionHierarchy(unittest.TestCase):
    def test_abstract_question_tidak_bisa_diinstansiasi(self) -> None:
        with self.assertRaises(TypeError):
            Question("Tidak boleh langsung dibuat")  # type: ignore[abstract]

    def test_multiple_choice_benar_salah_dan_invalid(self) -> None:
        soal = MultipleChoice(
            teks="Keyword untuk membuat abstract method di Python?",
            opsi={"A": "@staticmethod", "B": "@abstractmethod", "C": "@property"},
            kunci_jawaban="b",
            topik="Abstraction",
        )
        hasil_benar = soal.periksa("B")
        self.assertTrue(hasil_benar.benar)
        self.assertEqual(hasil_benar.skor, 100.0)

        hasil_salah = soal.periksa("a")
        self.assertFalse(hasil_salah.benar)
        self.assertEqual(hasil_salah.skor, 0.0)

        with self.assertRaises(SoalTidakValidError):
            soal.periksa("Z")

    def test_true_false_parsing_dan_invalid(self) -> None:
        soal = TrueFalse(
            teks="Frozen dataclass mencegah atribut diubah setelah dibuat.",
            kunci_jawaban=True,
            topik="Data Class",
        )
        self.assertTrue(soal.periksa("benar").benar)
        self.assertFalse(soal.periksa("salah").benar)

        with self.assertRaises(SoalTidakValidError):
            soal.periksa("mungkin")

    def test_short_essay_fallback_dan_injeksi_grader(self) -> None:
        rubrik = Rubrik(
            jawaban_acuan="Polimorfisme memungkinkan method sama berperilaku berbeda.",
            kata_kunci=(
                KataKunci("method sama", 0.5),
                KataKunci("berperilaku berbeda", 0.5),
            ),
        )
        soal = ShortEssay(
            teks="Jelaskan apa itu polimorfisme.",
            rubrik=rubrik,
            topik="Polymorphism",
        )

        # Tanpa grader eksternal (fallback bawaan)
        hasil_parsial = soal.periksa("Polimorfisme artinya method sama di banyak kelas.")
        self.assertAlmostEqual(hasil_parsial.skor, 50.0)
        self.assertFalse(hasil_parsial.benar)
        self.assertIn("berperilaku berbeda", hasil_parsial.konsep_hilang)

        # Dengan grader polimorfik (kontrak Anggota 2)
        hasil_custom = soal.periksa("Jawaban uji", grader=DummyGrader())
        self.assertTrue(hasil_custom.benar)
        self.assertEqual(hasil_custom.skor, 88.5)

    def test_serialisasi_round_trip_semua_tipe_soal(self) -> None:
        rubrik = Rubrik("Acuan", (KataKunci("kunci", 1.0),))
        daftar_soal: list[Question] = [
            MultipleChoice("Soal PG", {"A": "Satu", "B": "Dua"}, "A"),
            TrueFalse("Soal B/S", False),
            ShortEssay("Soal Esai", rubrik),
        ]
        for soal in daftar_soal:
            rekonstruksi = Question.from_dict(soal.to_dict())
            self.assertEqual(type(rekonstruksi), type(soal))
            self.assertEqual(rekonstruksi.id_soal, soal.id_soal)
            self.assertEqual(rekonstruksi.teks, soal.teks)


class TestCardAndDeck(unittest.TestCase):
    def setUp(self) -> None:
        self.soal_a = TrueFalse("Soal A", True, topik="OOP")
        self.soal_b = TrueFalse("Soal B", False, topik="OOP")

    def test_enkapsulasi_ease_factor_dan_state_atomik(self) -> None:
        kartu = Card(self.soal_a, card_id="k1")
        self.assertEqual(kartu.ease_factor, 2.5)

        # Atribut __ease_factor tidak dapat diakses langsung
        with self.assertRaises(AttributeError):
            _ = kartu.__ease_factor  # type: ignore[attr-defined]

        # Menolak nilai < 1.3 tanpa mengubah state sebelumnya
        with self.assertRaises(EaseFactorTidakValidError):
            kartu.ease_factor = 1.29
        self.assertEqual(kartu.ease_factor, 2.5)

        # Pembaruan jadwal gagal -> total_reviews tidak bertambah
        with self.assertRaises(EaseFactorTidakValidError):
            kartu.terapkan_jadwal(
                interval=6,
                repetitions=2,
                ease_factor=1.0,
                due_date=date.today() + timedelta(days=6),
                berhasil=True,
            )
        self.assertEqual(kartu.total_reviews, 0)
        self.assertEqual(kartu.interval, 0)

    def test_deck_composition_dunder_eafp_dan_prioritas(self) -> None:
        deck = Deck("Pemrograman Berorientasi Objek", "Materi UAS")
        with self.assertRaises(DeckKosongError):
            deck.jatuh_tempo()

        hari_ini = date.today()
        k_mudah = deck.tambah_soal(self.soal_a, card_id="mudah")
        k_sulit = deck.tambah_soal(self.soal_b, card_id="sulit")

        k_mudah.terapkan_jadwal(
            interval=1, repetitions=1, ease_factor=2.5, due_date=hari_ini, berhasil=True
        )
        k_sulit.terapkan_jadwal(
            interval=1, repetitions=0, ease_factor=2.1, due_date=hari_ini, berhasil=False
        )

        # Uji dunder methods (__len__, __contains__, __iter__)
        self.assertEqual(len(deck), 2)
        self.assertIn("sulit", deck)
        self.assertIn(k_mudah, deck)
        self.assertEqual(len(list(deck)), 2)

        # Uji pengurutan prioritas lewat Card.__lt__ (tingkat salah tertinggi duluan)
        antrean = deck.jatuh_tempo(referensi=hari_ini)
        self.assertEqual([k.card_id for k in antrean], ["sulit", "mudah"])

        # Uji EAFP & exception chaining (__cause__ == KeyError)
        with self.assertRaises(KartuTidakDitemukanError) as ctx:
            deck.ambil_kartu("tidak-ada")
        self.assertIsInstance(ctx.exception.__cause__, KeyError)


if __name__ == "__main__":
    unittest.main()

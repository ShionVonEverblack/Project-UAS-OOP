"""Unit test untuk strategi grader."""

from __future__ import annotations

import unittest

from grader import CombinedGrader, Grader, KeywordGrader, TfidfGrader
from models import KataKunci, Rubrik
from utils.exceptions import SoalTidakValidError


class TestGraderStrategies(unittest.TestCase):
    def setUp(self) -> None:
        self.rubrik = Rubrik(
            jawaban_acuan=(
                "Enkapsulasi adalah prinsip menyembunyikan data internal objek "
                "dan menyediakan akses terkendali melalui getter atau setter."
            ),
            kata_kunci=(
                KataKunci("menyembunyikan data", 0.5),
                KataKunci("getter", 0.25),
                KataKunci("setter", 0.25),
            ),
        )

    def test_abstract_grader_tidak_bisa_diinstansiasi(self) -> None:
        with self.assertRaises(TypeError):
            Grader()  # type: ignore[abstract]

    def test_keyword_grader_penuh_parsial_dan_kosong(self) -> None:
        grader = KeywordGrader()
        hasil_penuh = grader.nilai(
            "Enkapsulasi menyembunyikan data privat lalu diakses memakai getter dan setter.",
            self.rubrik,
        )
        self.assertTrue(hasil_penuh.benar)
        self.assertEqual(hasil_penuh.skor, 100.0)
        self.assertEqual(hasil_penuh.kualitas_saran, 5)
        self.assertEqual(hasil_penuh.konsep_hilang, ())

        hasil_parsial = grader.nilai(
            "Enkapsulasi berfungsi menyembunyikan data agar aman.",
            self.rubrik,
        )
        self.assertFalse(hasil_parsial.benar)
        self.assertAlmostEqual(hasil_parsial.skor, 50.0)
        self.assertEqual(hasil_parsial.konsep_hilang, ("getter", "setter"))

        with self.assertRaises(SoalTidakValidError):
            grader.nilai("   ", self.rubrik)

    def test_tfidf_grader_default_dan_fallback_manual(self) -> None:
        korpus = [
            "Polimorfisme memungkinkan satu method memiliki banyak perilaku berbeda.",
            "Inheritance mewariskan atribut dan method dari kelas induk ke anak.",
        ]
        for gunakan_sklearn in (True, False):
            with self.subTest(gunakan_sklearn=gunakan_sklearn):
                grader = TfidfGrader(
                    korpus_dek=korpus,
                    gunakan_sklearn=gunakan_sklearn,
                )
                hasil_mirip = grader.nilai(self.rubrik.jawaban_acuan, self.rubrik)
                self.assertGreaterEqual(hasil_mirip.skor, 99.0)
                self.assertTrue(hasil_mirip.benar)

                hasil_acak = grader.nilai(
                    "nasi goreng pedas di kantin kampus", self.rubrik
                )
                self.assertLess(hasil_acak.skor, 20.0)
                self.assertFalse(hasil_acak.benar)

                hasil_simbol = grader.nilai("??? !!!", self.rubrik)
                self.assertEqual(hasil_simbol.skor, 0.0)

    def test_combined_grader_bobot_dan_umpan_balik_konsep(self) -> None:
        grader = CombinedGrader(bobot_kata_kunci=0.6, bobot_tfidf=0.4)
        hasil = grader.nilai(
            "Enkapsulasi menyembunyikan data internal objek dengan property getter.",
            self.rubrik,
        )
        self.assertIn("setter", hasil.konsep_hilang)
        self.assertIn("menyembunyikan data", hasil.konsep_tercakup)
        self.assertIn("setter", hasil.umpan_balik)
        self.assertGreater(hasil.skor, 50.0)

        with self.assertRaises(ValueError):
            CombinedGrader(bobot_kata_kunci=0.0, bobot_tfidf=0.0)


if __name__ == "__main__":
    unittest.main()

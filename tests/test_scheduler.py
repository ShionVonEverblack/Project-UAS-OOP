from __future__ import annotations

import unittest
from datetime import date, timedelta

from grader import CombinedGrader
from models import (
    Card,
    Deck,
    KataKunci,
    MIN_EASE_FACTOR,
    MultipleChoice,
    Rubrik,
    ShortEssay,
    TrueFalse,
)
from scheduler import CramScheduler, SM2Scheduler, Scheduler
from services import StudySession
from utils.exceptions import (
    BagBugBagError,
    DeckKosongError,
    InvalidQualityScoreError,
    SoalTidakValidError,
)


class TestSchedulers(unittest.TestCase):
    def setUp(self) -> None:
        self.hari_ini = date(2026, 11, 30)
        self.soal = TrueFalse("Python mendukung multiple inheritance.", True, topik="OOP")

    def test_abstract_scheduler_tidak_bisa_diinstansiasi(self) -> None:
        with self.assertRaises(TypeError):
            Scheduler()

    def test_sm2_progresi_interval_dan_reset_saat_gagal(self) -> None:
        kartu = Card(self.soal, card_id="sm2-1", due_date=self.hari_ini)
        sm2 = SM2Scheduler()

        due1 = sm2.jadwalkan(kartu, 5, referensi=self.hari_ini)
        self.assertEqual(kartu.interval, 1)
        self.assertEqual(kartu.repetitions, 1)
        self.assertAlmostEqual(kartu.ease_factor, 2.6)
        self.assertEqual(due1, self.hari_ini + timedelta(days=1))

        due2 = sm2.jadwalkan(kartu, 4, referensi=due1)
        self.assertEqual(kartu.interval, 6)
        self.assertEqual(kartu.repetitions, 2)
        self.assertAlmostEqual(kartu.ease_factor, 2.6)
        self.assertEqual(due2, due1 + timedelta(days=6))

        due3 = sm2.jadwalkan(kartu, 4, referensi=due2)
        self.assertEqual(kartu.interval, 16)
        self.assertEqual(kartu.repetitions, 3)
        self.assertEqual(due3, due2 + timedelta(days=16))

        due4 = sm2.jadwalkan(kartu, 1, referensi=due3)
        self.assertEqual(kartu.interval, 1)
        self.assertEqual(kartu.repetitions, 0)
        self.assertEqual(kartu.total_salah, 1)
        self.assertEqual(due4, due3 + timedelta(days=1))

    def test_sm2_batas_bawah_ease_factor_dan_validasi_kualitas(self) -> None:
        kartu = Card(self.soal, ease_factor=1.35, due_date=self.hari_ini)
        sm2 = SM2Scheduler()
        sm2.jadwalkan(kartu, 3, referensi=self.hari_ini)
        self.assertEqual(kartu.ease_factor, MIN_EASE_FACTOR)

        with self.assertRaises(InvalidQualityScoreError):
            sm2.jadwalkan(kartu, 6, referensi=self.hari_ini)

    def test_cram_scheduler_memampatkan_interval_sebelum_ujian(self) -> None:
        kartu = Card(
            self.soal,
            interval=10,
            repetitions=3,
            ease_factor=2.5,
            due_date=self.hari_ini,
        )
        cram = CramScheduler(
            tanggal_ujian=self.hari_ini + timedelta(days=9),
            target_tinjauan=3,
        )
        due_baru = cram.jadwalkan(kartu, 5, referensi=self.hari_ini)
        self.assertEqual(kartu.interval, 3)
        self.assertEqual(due_baru, self.hari_ini + timedelta(days=3))


class TestStudySessionIntegration(unittest.TestCase):
    def setUp(self) -> None:
        self.hari_ini = date(2026, 11, 30)
        self.deck = Deck("Pemrograman Berorientasi Objek", "Persiapan UAS")

        self.deck.tambah_kartu(
            Card(
                question=MultipleChoice(
                    teks="Dekorator method abstrak di modul abc?",
                    opsi={"A": "@property", "B": "@abstractmethod"},
                    kunci_jawaban="B",
                    topik="Abstraction",
                ),
                card_id="c-pg",
                due_date=self.hari_ini,
            )
        )
        self.deck.tambah_kartu(
            Card(
                question=TrueFalse(
                    teks="Composition berarti objek bagian ikut hilang saat induk dihapus.",
                    kunci_jawaban=True,
                    topik="Relationship",
                ),
                card_id="c-tf",
                due_date=self.hari_ini,
            )
        )
        self.deck.tambah_kartu(
            Card(
                question=ShortEssay(
                    teks="Jelaskan manfaat Strategy Pattern dalam OOP.",
                    rubrik=Rubrik(
                        jawaban_acuan=(
                            "Strategy Pattern memungkinkan algoritma ditukar "
                            "saat runtime lewat polimorfisme."
                        ),
                        kata_kunci=(
                            KataKunci("algoritma", 0.5),
                            KataKunci("polimorfisme", 0.5),
                        ),
                    ),
                    topik="Design Pattern",
                ),
                card_id="c-esai",
                due_date=self.hari_ini,
            )
        )

    def test_sesi_end_to_end_semua_tipe_soal_dan_input_tidak_valid(self) -> None:
        sesi = StudySession(
            deck=self.deck,
            scheduler=SM2Scheduler(),
            grader=CombinedGrader(),
            referensi=self.hari_ini,
        )
        with self.assertRaises(BagBugBagError):
            sesi.jawab("B")

        antrean = sesi.mulai()
        self.assertEqual(len(antrean), 3)

        for _ in range(3):
            kartu_aktif = sesi.kartu_berikutnya()
            self.assertIsNotNone(kartu_aktif)
            assert kartu_aktif is not None
            tipe = kartu_aktif.question.tipe()
            if tipe == "multiple_choice":
                with self.assertRaises(SoalTidakValidError):
                    sesi.jawab("Z")
                self.assertIs(sesi.kartu_berikutnya(), kartu_aktif)
                hasil, log = sesi.jawab("B")
                self.assertTrue(hasil.benar)
                self.assertEqual(log.interval_baru, 1)
            elif tipe == "true_false":
                hasil, log = sesi.jawab("benar")
                self.assertTrue(hasil.benar)
                self.assertEqual(log.kualitas, 5)
            else:
                hasil, log = sesi.jawab(
                    "Strategy Pattern memungkinkan algoritma ditukar secara "
                    "fleksibel dengan polimorfisme."
                )
                self.assertTrue(hasil.benar)
                self.assertEqual(hasil.konsep_hilang, ())
                self.assertGreaterEqual(log.skor, 75.0)

        rekap = sesi.selesai()
        self.assertEqual(rekap["total_dijawab"], 3)
        self.assertEqual(rekap["total_benar"], 3)
        self.assertEqual(rekap["akurasi"], 100.0)
        self.assertEqual(rekap["sisa_antrean"], 0)

    def test_sesi_pada_deck_kosong_angkat_error(self) -> None:
        deck_kosong = Deck("Kosong")
        sesi = StudySession(deck=deck_kosong, scheduler=SM2Scheduler())
        with self.assertRaises(DeckKosongError):
            sesi.mulai()


if __name__ == "__main__":
    unittest.main()

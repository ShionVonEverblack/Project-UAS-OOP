"""Unit test untuk storage SQLite, file handling, AnalyticsService, dan Notifier."""

from __future__ import annotations

import csv
import json
import unittest
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from models import ReviewLog
from services import (
    AnalyticsService,
    ConsoleNotifier,
    Notifier,
    ReminderService,
    WhatsAppNotifier,
)
from storage import Repository, buat_deck_contoh, isi_data_awal_jika_kosong
from utils import (
    catat_log_aktivitas,
    ekspor_deck_json,
    ekspor_riwayat_csv,
    impor_deck_json,
)
from utils.exceptions import BagBugBagError


class TestStorageAndFileHandling(unittest.TestCase):
    def test_repository_persistensi_deck_kartu_dan_review_log(self) -> None:
        with TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "test.db"
            repo = Repository(db_path)

            daftar_awal = isi_data_awal_jika_kosong(repo)
            self.assertEqual(len(daftar_awal), 2)

            # Memanggil ulang seed tidak boleh menggandakan deck
            self.assertEqual(len(isi_data_awal_jika_kosong(repo)), 2)

            # Update 1 kartu lalu simpan ulang
            deck_pbo = repo.muat_deck("deck-pbo")
            self.assertIsNotNone(deck_pbo)
            assert deck_pbo is not None
            kartu = deck_pbo.ambil_kartu("card-pbo-1")
            besok = date.today() + timedelta(days=1)
            kartu.terapkan_jadwal(
                interval=1, repetitions=1, ease_factor=2.6, due_date=besok, berhasil=True
            )
            repo.simpan_kartu(deck_pbo.deck_id, kartu)
            repo.simpan_review_log(
                deck_pbo.deck_id,
                ReviewLog(
                    card_id=kartu.card_id,
                    kualitas=5,
                    skor=100.0,
                    interval_baru=1,
                    ease_factor_baru=2.6,
                ),
            )

            # Buka ulang Repository baru pada file DB yang sama (uji persistensi)
            repo_ulang = Repository(db_path)
            deck_pulih = repo_ulang.muat_deck("deck-pbo")
            self.assertIsNotNone(deck_pulih)
            assert deck_pulih is not None
            kartu_pulih = deck_pulih.ambil_kartu("card-pbo-1")
            self.assertEqual(kartu_pulih.interval, 1)
            self.assertAlmostEqual(kartu_pulih.ease_factor, 2.6)
            self.assertEqual(len(repo_ulang.ambil_riwayat(deck_id="deck-pbo")), 1)

            # Uji hapus deck CASCADE
            self.assertTrue(repo_ulang.hapus_deck("deck-pbo"))
            self.assertIsNone(repo_ulang.muat_deck("deck-pbo"))
            self.assertEqual(len(repo_ulang.ambil_riwayat(deck_id="deck-pbo")), 0)

    def test_file_handling_json_csv_dan_log_append(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            deck_asli = buat_deck_contoh()[0]

            # Round-trip JSON Deck
            path_json = ekspor_deck_json(deck_asli, root / "deck.json")
            deck_impor = impor_deck_json(path_json)
            self.assertEqual(deck_impor.nama, deck_asli.nama)
            self.assertEqual(len(deck_impor), len(deck_asli))

            # CSV kosong tetap memiliki header
            path_csv_kosong = ekspor_riwayat_csv([], root / "kosong.csv")
            with open(path_csv_kosong, "r", encoding="utf-8", newline="") as file:
                baris = list(csv.reader(file))
            self.assertEqual(len(baris), 1)
            self.assertEqual(baris[0][0], "waktu_review")

            # Log mode append mempertahankan baris sebelumnya
            path_log = root / "aktivitas.log"
            catat_log_aktivitas("Baris pertama", path_log)
            catat_log_aktivitas("Baris kedua", path_log)
            with open(path_log, "r", encoding="utf-8") as file:
                isi_log = file.read().splitlines()
            self.assertEqual(len(isi_log), 2)
            self.assertIn("Baris pertama", isi_log[0])
            self.assertIn("Baris kedua", isi_log[1])


class TestAnalyticsAndNotifier(unittest.TestCase):
    def test_analytics_akurasi_kartu_tersulit_dan_ekspor(self) -> None:
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = Repository(root / "analytics.db")
            isi_data_awal_jika_kosong(repo)

            deck = repo.muat_deck("deck-pbo")
            assert deck is not None
            k1 = deck.ambil_kartu("card-pbo-1")
            k2 = deck.ambil_kartu("card-pbo-2")

            k1.terapkan_jadwal(
                interval=1, repetitions=1, ease_factor=2.6, due_date=date.today(), berhasil=True
            )
            k2.terapkan_jadwal(
                interval=1, repetitions=0, ease_factor=2.0, due_date=date.today(), berhasil=False
            )
            repo.simpan_deck(deck)

            repo.simpan_review_log("deck-pbo", ReviewLog(k1.card_id, 5, 100.0, 1, 2.6))
            repo.simpan_review_log("deck-pbo", ReviewLog(k2.card_id, 1, 0.0, 1, 2.0))

            analytics = AnalyticsService(repo)
            self.assertAlmostEqual(analytics.akurasi_deck("deck-pbo"), 50.0)
            self.assertAlmostEqual(analytics.rata_rata_skor("deck-pbo"), 50.0)

            tersulit = analytics.kartu_tersulit("deck-pbo", batas=2)
            self.assertEqual(tersulit[0].card_id, "card-pbo-2")

            path_json = analytics.ekspor_laporan(root / "rekap.json", format_ekspor="json")
            with open(path_json, "r", encoding="utf-8") as file:
                data = json.load(file)
            self.assertEqual(data["total_review"], 2)
            self.assertEqual(data["akurasi_global"], 50.0)

    def test_notifier_abc_dan_fallback_reminder(self) -> None:
        with self.assertRaises(TypeError):
            Notifier()  # type: ignore[abstract]

        with TemporaryDirectory() as tmp:
            repo = Repository(Path(tmp) / "reminder.db")
            isi_data_awal_jika_kosong(repo)

            wa_kosong = WhatsAppNotifier(nomor_tujuan="", endpoint_url="", api_token="")
            with self.assertRaises(BagBugBagError):
                wa_kosong.kirim("Tes")

            console = ConsoleNotifier(cetak_ke_layar=False)
            service = ReminderService(
                repository=repo,
                notifier=wa_kosong,
                fallback_notifier=console,
            )
            berhasil, kanal = service.kirim_pengingat()
            self.assertTrue(berhasil)
            self.assertIn("fallback", kanal)
            self.assertEqual(len(console.riwayat_pesan), 1)
            self.assertIn("kartu siap ditinjau", console.riwayat_pesan[0])


if __name__ == "__main__":
    unittest.main()
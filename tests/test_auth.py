from __future__ import annotations

import os
import random
import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from models import Deck, Pengguna, ReviewLog, TrueFalse
from scheduler import SM2Scheduler
from services import AuthService, StudySession
from storage import Repository
from utils import (
    AutentikasiGagalError,
    DataPenggunaTidakValidError,
    DatabaseError,
    UsernameSudahDipakaiError,
    ekspor_deck_json,
    impor_deck_json,
)


class _DiFolderSementara(unittest.TestCase):
    """Jalankan test di folder sementara supaya log aktivitas tidak mengotori repo."""

    def setUp(self) -> None:
        self._tmp = TemporaryDirectory()
        self._cwd_lama = os.getcwd()
        os.chdir(self._tmp.name)
        self.root = Path(self._tmp.name)

    def tearDown(self) -> None:
        os.chdir(self._cwd_lama)
        self._tmp.cleanup()


class TestPengguna(unittest.TestCase):
    def test_password_disimpan_sebagai_hash_dan_bisa_dicocokkan(self) -> None:
        pengguna = Pengguna.buat_baru("Farell_01", "Farell  Edward", "rahasia123")
        self.assertEqual(pengguna.username, "farell_01")
        self.assertEqual(pengguna.nama_lengkap, "Farell Edward")
        self.assertEqual(pengguna.nama_panggilan, "Farell")
        self.assertNotIn("rahasia123", pengguna.password_hash)
        self.assertTrue(pengguna.cocokkan_password("rahasia123"))
        self.assertFalse(pengguna.cocokkan_password("rahasia124"))

    def test_validasi_username_dan_password(self) -> None:
        with self.assertRaises(DataPenggunaTidakValidError):
            Pengguna.buat_baru("ab", "Nama", "rahasia123")
        with self.assertRaises(DataPenggunaTidakValidError):
            Pengguna.buat_baru("nama spasi", "Nama", "rahasia123")
        with self.assertRaises(DataPenggunaTidakValidError):
            Pengguna.buat_baru("valid_user", "Nama", "123")
        with self.assertRaises(DataPenggunaTidakValidError):
            Pengguna.buat_baru("valid_user", "   ", "rahasia123")


class TestAuthService(_DiFolderSementara):
    def test_daftar_masuk_dan_keluar(self) -> None:
        repo = Repository(self.root / "auth.db")
        auth = AuthService(repo)

        pengguna = auth.daftar("reza", "Muhammad Ibnu Reza", "rahasia123", "rahasia123")
        self.assertFalse(auth.sudah_masuk)

        masuk = auth.masuk("REZA", "rahasia123")
        self.assertEqual(masuk, pengguna)
        self.assertTrue(auth.sudah_masuk)
        # akun baru langsung mendapat deck contoh
        self.assertEqual(len(auth.repository_pengguna().muat_semua_deck()), 4)

        auth.keluar()
        self.assertIsNone(auth.pengguna_aktif)
        with self.assertRaises(AutentikasiGagalError):
            auth.repository_pengguna()

    def test_login_gagal_dan_username_ganda(self) -> None:
        auth = AuthService(Repository(self.root / "auth.db"))
        auth.daftar("randika", "Randika Aria", "rahasia123", "rahasia123")

        with self.assertRaises(AutentikasiGagalError):
            auth.masuk("randika", "salah-password")
        with self.assertRaises(AutentikasiGagalError):
            auth.masuk("tidak_ada", "rahasia123")
        with self.assertRaises(UsernameSudahDipakaiError):
            auth.daftar("Randika", "Orang Lain", "rahasia123", "rahasia123")
        with self.assertRaises(DataPenggunaTidakValidError):
            auth.daftar("farell", "Farell", "rahasia123", "beda123")


class TestDataPerPengguna(_DiFolderSementara):
    def test_deck_dan_riwayat_terpisah_antar_pengguna(self) -> None:
        repo = Repository(self.root / "multi.db")
        auth = AuthService(repo)
        a = auth.daftar("user_a", "User A", "rahasia123", "rahasia123")
        b = auth.daftar("user_b", "User B", "rahasia123", "rahasia123")
        repo_a = repo.untuk_pengguna(a)
        repo_b = repo.untuk_pengguna(b)

        deck_a = repo_a.muat_semua_deck()[0]
        deck_b = repo_b.muat_semua_deck()[0]
        self.assertNotEqual(deck_a.deck_id, deck_b.deck_id)
        self.assertIsNone(repo_b.muat_deck(deck_a.deck_id))

        kartu_a = deck_a.daftar_kartu()[0]
        repo_a.simpan_review_log(deck_a.deck_id, ReviewLog(kartu_a.card_id, 5, 100.0, 1, 2.6))
        self.assertEqual(len(repo_a.ambil_riwayat()), 1)
        self.assertEqual(len(repo_b.ambil_riwayat()), 0)

        # pengguna B tidak bisa menghapus atau menimpa deck milik A
        self.assertFalse(repo_b.hapus_deck(deck_a.deck_id))
        self.assertFalse(repo_b.hapus_kartu(kartu_a.card_id))
        with self.assertRaises(DatabaseError):
            repo_b.simpan_deck(deck_a)
        # deck baru milik B yang memakai ID kartu milik A juga ditolak
        deck_curi = Deck("Curian")
        deck_curi.tambah_kartu(kartu_a)
        with self.assertRaises(DatabaseError):
            repo_b.simpan_deck(deck_curi)
        self.assertIsNotNone(repo_a.muat_deck(deck_a.deck_id))

        self.assertIn("Struktur Data & Algoritma", repo_a.daftar_mata_kuliah())

    def test_database_versi_lama_dimigrasi(self) -> None:
        db_lama = self.root / "lama.db"
        conn = sqlite3.connect(db_lama)
        conn.executescript(
            """
            CREATE TABLE decks (
                deck_id TEXT PRIMARY KEY, nama TEXT NOT NULL,
                deskripsi TEXT NOT NULL DEFAULT ''
            );
            INSERT INTO decks VALUES ('deck-lama', 'Deck Lama', '');
            """
        )
        conn.commit()
        conn.close()

        repo = Repository(db_lama)
        deck = repo.muat_deck("deck-lama")
        assert deck is not None
        self.assertEqual(deck.mata_kuliah, Deck.MATA_KULIAH_DEFAULT)


class TestDeckMataKuliahDanSesiAcak(_DiFolderSementara):
    def _deck_isi(self, jumlah: int) -> Deck:
        deck = Deck("Latihan", mata_kuliah="  Struktur   Data ")
        for i in range(jumlah):
            deck.tambah_soal(TrueFalse(teks=f"Pernyataan {i}", kunci_jawaban=True))
        return deck

    def test_mata_kuliah_dan_salinan_deck(self) -> None:
        self.assertEqual(Deck("A").mata_kuliah, "Umum")
        deck = self._deck_isi(3)
        self.assertEqual(deck.mata_kuliah, "Struktur Data")

        salinan = deck.salin_dengan_id_baru()
        self.assertNotEqual(salinan.deck_id, deck.deck_id)
        self.assertEqual(len(salinan), 3)
        self.assertTrue(set(k.card_id for k in salinan).isdisjoint(k.card_id for k in deck))

        deck_impor = impor_deck_json(ekspor_deck_json(deck, self.root / "d.json"))
        self.assertEqual(deck_impor.mata_kuliah, "Struktur Data")

    def test_sesi_acak_latihan_bebas_dan_waktu_habis(self) -> None:
        deck = self._deck_isi(6)
        urutan_asli = [k.card_id for k in sorted(deck.daftar_kartu())]

        sesi = StudySession(
            deck, SM2Scheduler(), acak=True, semua_kartu=True, rng=random.Random(7)
        )
        antrean = [k.card_id for k in sesi.mulai()]
        self.assertEqual(sorted(antrean), sorted(urutan_asli))
        self.assertNotEqual(antrean, urutan_asli)
        self.assertEqual((sesi.total_soal, sesi.nomor_soal), (6, 1))

        hasil, log = sesi.waktu_habis()
        self.assertFalse(hasil.benar)
        self.assertEqual((log.kualitas, log.interval_baru), (0, 1))
        self.assertEqual(sesi.nomor_soal, 2)

        sesi.jawab("Benar")
        rekap = sesi.selesai()
        self.assertEqual(rekap["total_soal"], 6)
        self.assertEqual(rekap["total_dijawab"], 2)
        self.assertEqual(rekap["total_benar"], 1)


if __name__ == "__main__":
    unittest.main()

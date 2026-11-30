"""Skrip demonstrasi otomatis end-to-end seluruh fitur inti BagBugBag (Checkpoint 1)."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from tempfile import TemporaryDirectory

from grader import CombinedGrader, TfidfGrader
from models import ShortEssay
from scheduler import SM2Scheduler
from services import (
    AnalyticsService,
    ConsoleNotifier,
    ReminderService,
    StudySession,
    WhatsAppNotifier,
)
from storage import Repository, isi_data_awal_jika_kosong
from utils import catat_log_aktivitas, ekspor_deck_json, impor_deck_json
from utils.exceptions import SoalTidakValidError


def jalankan_demo() -> None:
    print("=== SIMULASI END-TO-END BAGBUGBAG (CHECKPOINT 1) ===\n")

    with TemporaryDirectory() as folder_tmp:
        root = Path(folder_tmp)
        repo = Repository(root / "demo_bagbugbag.db")
        daftar_deck = isi_data_awal_jika_kosong(repo)

        deck_pbo = daftar_deck[0]
        print(f"1. Database SQLite siap. Memuat {deck_pbo}")

        # Bangun korpus teks acuan agar bobot IDF pada TfidfGrader bermakna
        korpus = [
            k.question.rubrik.jawaban_acuan
            for k in deck_pbo
            if isinstance(k.question, ShortEssay)
        ]
        grader = CombinedGrader(
            bobot_kata_kunci=0.6,
            bobot_tfidf=0.4,
            tfidf_grader=TfidfGrader(korpus_dek=korpus),
        )
        sesi = StudySession(
            deck=deck_pbo,
            scheduler=SM2Scheduler(),
            grader=grader,
            referensi=date.today(),
        )
        antrean = sesi.mulai()
        print(f"2. Sesi belajar dimulai ({len(antrean)} kartu jatuh tempo).\n")

        # Simulasi jawaban untuk semua kartu (termasuk 1 uji error & 1 esai parsial)
        for idx in range(len(antrean)):
            kartu = sesi.kartu_berikutnya()
            if kartu is None:
                break
            soal = kartu.question
            print(f"   Soal {idx + 1}: {soal}")

            if soal.tipe() == "multiple_choice":
                try:
                    sesi.jawab("Z")  # Uji custom exception input tidak valid
                except SoalTidakValidError as err:
                    print(f"   [Uji Error Handling] Tertangkap: {err}")
                hasil, log = sesi.jawab("B")
            elif soal.tipe() == "true_false":
                hasil, log = sesi.jawab("benar")
            elif soal.id_soal == "pbo-es-1":
                hasil, log = sesi.jawab(
                    "Enkapsulasi bertujuan menyembunyikan data dengan atribut privat "
                    "lalu diakses memakai property dan setter."
                )
            else:
                hasil, log = sesi.jawab(
                    "Polimorfisme membuat banyak kelas memakai method sama."
                )

            repo.simpan_kartu(deck_pbo.deck_id, kartu)
            repo.simpan_review_log(deck_pbo.deck_id, log)
            print(
                f"   -> Skor: {hasil.skor:.1f} | Kualitas SM-2: {log.kualitas} "
                f"| Interval baru: {log.interval_baru} hari | EF: {log.ease_factor_baru:.2f}"
            )
            print(f"   -> Umpan balik: {hasil.umpan_balik}\n")

        rekap_sesi = sesi.selesai()
        print(
            f"3. Sesi selesai | Akurasi: {rekap_sesi['akurasi']}% "
            f"| Rata-rata skor: {rekap_sesi['rata_rata_skor']}"
        )

        # Analitik & File Handling (CSV, JSON, dan Log)
        analytics = AnalyticsService(repo)
        path_csv = analytics.ekspor_laporan(root / "riwayat.csv", format_ekspor="csv")
        path_json = analytics.ekspor_laporan(root / "ringkasan.json", format_ekspor="json")
        path_deck = ekspor_deck_json(deck_pbo, root / "deck_pbo.json")
        deck_pulih = impor_deck_json(path_deck)
        path_log = catat_log_aktivitas("Demo simulasi selesai dijalankan.", root / "app.log")

        print(f"4. File handling sukses: {path_csv.name}, {path_json.name}, {path_log.name}")
        print(f"   Verifikasi impor JSON Deck: {deck_pulih}")

        # Uji polimorfisme Notifier (WhatsApp belum diset -> fallback ke ConsoleNotifier)
        reminder = ReminderService(
            repository=repo,
            notifier=WhatsAppNotifier(),
            fallback_notifier=ConsoleNotifier(cetak_ke_layar=True),
        )
        berhasil, kanal = reminder.kirim_pengingat()
        print(f"5. Status pengingat: {'Terkirim' if berhasil else 'Gagal'} via {kanal}")


if __name__ == "__main__":
    jalankan_demo()
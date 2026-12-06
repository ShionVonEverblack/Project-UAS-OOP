"""Entry point utama aplikasi BagBugBag (GUI Tkinter default, mendukung mode --cli)."""

from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

from grader import CombinedGrader, TfidfGrader
from models import (
    Deck,
    KataKunci,
    MultipleChoice,
    Rubrik,
    ShortEssay,
    TrueFalse,
)
from scheduler import CramScheduler, SM2Scheduler, Scheduler
from services import (
    AnalyticsService,
    ConsoleNotifier,
    ReminderService,
    StudySession,
    WhatsAppNotifier,
)
from storage import Repository, isi_data_awal_jika_kosong
from utils import catat_log_aktivitas, ekspor_deck_json, impor_deck_json
from utils.exceptions import BagBugBagError


def _pilih_deck(daftar_deck: list[Deck]) -> Deck | None:
    if not daftar_deck:
        print("Belum ada Deck yang tersedia.")
        return None
    print("\nDaftar Deck:")
    for idx, deck in enumerate(daftar_deck, start=1):
        due = sum(1 for k in deck if k.is_jatuh_tempo())
        print(f"  {idx}. {deck.nama} ({len(deck)} kartu | {due} jatuh tempo)")
    try:
        pilihan = int(input("Pilih nomor Deck: ").strip())
        if 1 <= pilihan <= len(daftar_deck):
            return daftar_deck[pilihan - 1]
    except ValueError:
        pass
    print("Pilihan Deck tidak valid.")
    return None


def _pilih_scheduler() -> Scheduler:
    print("\nPilih Mode Penjadwalan:")
    print("  1. SM-2 Standar (Spaced Repetition)")
    print("  2. Cram Mode (Kejar Tanggal Ujian)")
    mode = input("Pilihan (1/2): ").strip()
    if mode == "2":
        tgl_str = input("Masukkan tanggal ujian (YYYY-MM-DD): ").strip()
        try:
            tgl_ujian = date.fromisoformat(tgl_str)
            return CramScheduler(tanggal_ujian=tgl_ujian, target_tinjauan=3)
        except ValueError:
            print("Format tanggal tidak valid, beralih ke SM-2 Standar.")
    return SM2Scheduler()


def jalankan_sesi_belajar(repo: Repository) -> None:
    daftar_deck = repo.muat_semua_deck()
    deck = _pilih_deck(daftar_deck)
    if deck is None:
        return

    scheduler = _pilih_scheduler()
    korpus = [
        k.question.rubrik.jawaban_acuan
        for k in deck
        if isinstance(k.question, ShortEssay)
    ]
    grader = CombinedGrader(tfidf_grader=TfidfGrader(korpus_dek=korpus))
    sesi = StudySession(deck=deck, scheduler=scheduler, grader=grader)

    try:
        antrean = sesi.mulai()
    except BagBugBagError as err:
        print(f"[INFO] {err}")
        return

    if not antrean:
        print(f"Semua kartu pada deck '{deck.nama}' belum jatuh tempo hari ini.")
        return

    print(f"\n=== Sesi Belajar: {deck.nama} ({len(antrean)} kartu) ===")
    while (kartu := sesi.kartu_berikutnya()) is not None:
        soal = kartu.question
        print(f"\n{soal}")
        if isinstance(soal, MultipleChoice):
            for label, isi in soal.opsi.items():
                print(f"  {label}. {isi}")
            prompt = "Jawaban Anda (label opsi / ketik 'keluar'): "
        elif isinstance(soal, TrueFalse):
            prompt = "Jawaban Anda (Benar/Salah / ketik 'keluar'): "
        else:
            prompt = "Jawaban esai singkat Anda (ketik 'keluar' untuk berhenti): "

        jawaban = input(prompt).strip()
        if jawaban.lower() == "keluar":
            break

        try:
            hasil, log = sesi.jawab(jawaban)
            repo.simpan_kartu(deck.deck_id, kartu)
            repo.simpan_review_log(deck.deck_id, log)
            print(
                f"Skor: {hasil.skor:.1f} | Kualitas: {log.kualitas}/5 "
                f"| Jadwal ulang: {log.interval_baru} hari (EF={log.ease_factor_baru:.2f})"
            )
            print(f"Umpan balik: {hasil.umpan_balik}")
        except BagBugBagError as err:
            print(f"[PERINGATAN] {err} Silakan ulangi jawaban untuk soal ini.")

    rekap = sesi.selesai()
    catat_log_aktivitas(
        f"Sesi '{deck.nama}' selesai: {rekap['total_dijawab']} soal, akurasi {rekap['akurasi']}%."
    )
    print(
        f"\nRekap Sesi -> Dijawab: {rekap['total_dijawab']} | Benar: {rekap['total_benar']} "
        f"| Akurasi: {rekap['akurasi']}% | Rata-rata Skor: {rekap['rata_rata_skor']}"
    )


def tambah_soal_baru(repo: Repository) -> None:
    daftar_deck = repo.muat_semua_deck()
    deck = _pilih_deck(daftar_deck)
    if deck is None:
        return

    print("\nTipe Soal: 1. Pilihan Ganda | 2. Benar/Salah | 3. Esai Singkat")
    tipe = input("Pilih tipe (1/2/3): ").strip()
    teks = input("Teks pertanyaan: ").strip()
    topik = input("Topik materi: ").strip() or "Umum"

    try:
        if tipe == "1":
            opsi = {
                "A": input("Opsi A: ").strip(),
                "B": input("Opsi B: ").strip(),
                "C": input("Opsi C: ").strip(),
            }
            kunci = input("Kunci (A/B/C): ").strip().upper()
            soal = MultipleChoice(teks=teks, opsi=opsi, kunci_jawaban=kunci, topik=topik)
        elif tipe == "2":
            kunci_str = input("Kunci (Benar/Salah): ").strip().lower()
            soal = TrueFalse(
                teks=teks,
                kunci_jawaban=kunci_str in {"benar", "true", "b"},
                topik=topik,
            )
        elif tipe == "3":
            acuan = input("Jawaban acuan rubrik: ").strip()
            kata_raw = input("Kata kunci (pisahkan dengan koma): ").strip()
            kata_list = tuple(
                KataKunci(k.strip(), 1.0) for k in kata_raw.split(",") if k.strip()
            )
            soal = ShortEssay(teks=teks, rubrik=Rubrik(acuan, kata_list), topik=topik)
        else:
            print("Tipe soal tidak dikenal.")
            return

        kartu = deck.tambah_soal(soal)
        repo.simpan_kartu(deck.deck_id, kartu)
        catat_log_aktivitas(f"Tambah soal {soal.tipe()} ke deck '{deck.nama}'.")
        print(f"Berhasil menambahkan kartu {kartu.card_id} ke '{deck.nama}'.")
    except (BagBugBagError, ValueError) as err:
        print(f"[ERROR] Gagal menambahkan soal: {err}")


def tampilkan_statistik(analytics: AnalyticsService, repo: Repository) -> None:
    rekap = analytics.ringkasan_performa()
    print("\n=== STATISTIK PERFORMA BAGBUGBAG ===")
    print(f"Total Deck           : {rekap['total_deck']}")
    print(f"Total Kartu          : {rekap['total_kartu']}")
    print(f"Jatuh Tempo Hari Ini : {rekap['total_jatuh_tempo']}")
    print(f"Total Review         : {rekap['total_review']}")
    print(f"Akurasi Global       : {rekap['akurasi_global']}%")
    print(f"Rata-rata Skor       : {rekap['rata_rata_skor_global']}")

    print("\nRincian per Deck:")
    for item in rekap["rincian_deck"]:  # type: ignore[union-attr]
        print(
            f"  - {item['nama']}: {item['jumlah_kartu']} kartu, "
            f"{item['jatuh_tempo']} due, akurasi {item['akurasi']}%"
        )

    deck = _pilih_deck(repo.muat_semua_deck())
    if deck is not None:
        sulit = analytics.kartu_tersulit(deck.deck_id, batas=3)
        print(f"\nTop {len(sulit)} Kartu Tersulit di '{deck.nama}':")
        for k in sulit:
            print(
                f"  - [{k.card_id}] Salah {k.tingkat_kesalahan * 100:.1f}% | "
                f"EF={k.ease_factor:.2f} | {k.question.teks}"
            )


def menu_ekspor_impor(analytics: AnalyticsService, repo: Repository) -> None:
    print("\n1. Ekspor Riwayat Review ke CSV")
    print("2. Ekspor Ringkasan Statistik ke JSON")
    print("3. Ekspor Deck ke JSON")
    print("4. Impor Deck dari JSON")
    aksi = input("Pilih aksi (1-4): ").strip()

    try:
        folder = Path("exports")
        if aksi == "1":
            tujuan = analytics.ekspor_laporan(
                folder / "riwayat_review.csv", format_ekspor="csv"
            )
            print(f"Berhasil ekspor CSV ke: {tujuan}")
        elif aksi == "2":
            tujuan = analytics.ekspor_laporan(
                folder / "ringkasan_performa.json", format_ekspor="json"
            )
            print(f"Berhasil ekspor JSON ke: {tujuan}")
        elif aksi == "3":
            deck = _pilih_deck(repo.muat_semua_deck())
            if deck is not None:
                tujuan = ekspor_deck_json(deck, folder / f"{deck.deck_id}.json")
                print(f"Berhasil ekspor Deck ke: {tujuan}")
        elif aksi == "4":
            path_impor = input("Masukkan path file JSON Deck: ").strip()
            deck_baru = impor_deck_json(path_impor)
            repo.simpan_deck(deck_baru)
            print(f"Berhasil mengimpor {deck_baru} ke SQLite.")
        else:
            print("Pilihan tidak valid.")
    except (BagBugBagError, ValueError, OSError) as err:
        print(f"[ERROR] Operasi file gagal: {err}")


def main() -> None:
    repo = Repository("data/bagbugbag.db")
    isi_data_awal_jika_kosong(repo)
    analytics = AnalyticsService(repo)
    reminder = ReminderService(
        repository=repo,
        notifier=WhatsAppNotifier(),
        fallback_notifier=ConsoleNotifier(cetak_ke_layar=True),
    )

    while True:
        print("\n=== BAGBUGBAG: ADAPTIVE LEARNING CLI ===")
        print("1. Mulai Sesi Belajar (SM-2 / Cram Mode)")
        print("2. Tambah Soal ke Deck")
        print("3. Lihat Statistik & Kartu Tersulit")
        print("4. Ekspor / Impor Data (CSV & JSON)")
        print("5. Cek & Kirim Pengingat Harian")
        print("0. Keluar")

        pilihan = input("Pilih menu: ").strip()
        if pilihan == "1":
            jalankan_sesi_belajar(repo)
        elif pilihan == "2":
            tambah_soal_baru(repo)
        elif pilihan == "3":
            tampilkan_statistik(analytics, repo)
        elif pilihan == "4":
            menu_ekspor_impor(analytics, repo)
        elif pilihan == "5":
            berhasil, kanal = reminder.kirim_pengingat()
            print(f"Status pengingat: {'Berhasil' if berhasil else 'Gagal'} ({kanal}).")
        elif pilihan == "0":
            print("Terima kasih telah belajar bersama BagBugBag!")
            break
        else:
            print("Menu tidak dikenal.")


if __name__ == "__main__":
    if "--cli" in sys.argv:
        main()
    else:
        from gui import jalankan_gui

        jalankan_gui()

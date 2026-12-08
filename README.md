# BagBugBag: Adaptive Learning Application

Aplikasi desktop Python berbasis Pemrograman Berorientasi Objek (OOP) untuk membantu mahasiswa belajar secara terarah melalui penjadwalan adaptif **SuperMemo SM-2**, **Cram Mode**, penilaian jawaban esai singkat otomatis berbasis **Rubrik Kata Kunci + TF-IDF Cosine Similarity**, penyimpanan permanen **SQLite**, serta antarmuka grafis **CustomTkinter** dengan akun pengguna per mahasiswa.

## Pembagian Modul Tim

### Checkpoint 1 - Core OOP & CLI (Minggu ke-14)

- **Anggota 1 (Muhammad Ibnu Reza - 25032014031):** `models/`, `utils/exceptions.py`, `tests/test_models.py`
- **Anggota 2 (Farell Edward Surya Muler - 25032014039):** `grader/`, `scheduler/`, `services/study_session.py`, `tests/test_grader.py`, `tests/test_scheduler.py`
- **Anggota 3 (Randika Aria Baskara - 25032014075):** `storage/`, `utils/file_handler.py`, `services/analytics.py`, `services/notifier.py`, `main.py`, `demo_simulasi.py`, `tests/test_storage.py`

### Checkpoint 2 - GUI Tkinter & Integrasi (Minggu ke-15)

- **Muhammad Ibnu Reza (25032014031):** `storage/repository.py` (`hapus_kartu()`), `gui/__init__.py`, `gui/app.py`, `gui/tab_stats.py`, pembaruan `main.py` (`feat/gui-app-stats`)
- **Farell Edward Surya Muler (25032014039):** perbaikan `due_date` eksplisit pada `tests/test_scheduler.py`, `gui/tab_study.py` (`feat/gui-study`)
- **Randika Aria Baskara (25032014075):** `gui/tab_deck.py` (`feat/gui-deck`)

### Revisi setelah Checkpoint 2 (saran dosen)

Berdasarkan masukan presentasi Checkpoint 2, GUI dirombak memakai CustomTkinter:

- Halaman **masuk & daftar akun** (`HalamanMasuk`, `AuthService`, `Pengguna`). Password disimpan sebagai hash PBKDF2, dan tiap akun hanya melihat deck serta riwayat miliknya.
- **Beranda** berisi ringkasan, ajakan mengulang kartu yang jatuh tempo, dan kartu **mata kuliah** dengan ikon (`HalamanBeranda`).
- Halaman **mata kuliah** untuk memilih deck dan cara berlatih: Ulangan Terjadwal (SM-2), Latihan Acak, atau Persiapan Ujian (Cram), plus batas waktu per soal (`HalamanMataKuliah`, `OpsiLatihan`).
- **Kuis** satu soal per layar dengan timer, skor, umpan balik benar/salah langsung, rekomendasi jadwal ulang, dan rekap akhir (`TabStudy`).

## Struktur Folder

```text
BagBugBag/
├── assets/
│   └── icons/                  # Ikon Tabler (MIT), diwarnai ulang saat runtime
├── docs/
│   └── uml_class_diagram.png   # Diagram kelas UML
├── grader/
│   ├── __init__.py
│   ├── base.py                 # Grader (abstract)
│   └── strategies.py           # KeywordGrader, TfidfGrader, CombinedGrader
├── gui/
│   ├── __init__.py
│   ├── app.py                  # BagBugBagApp (jendela utama) & KerangkaUtama (sidebar + konten)
│   ├── halaman_masuk.py        # Halaman masuk & daftar akun
│   ├── halaman_beranda.py      # Beranda: ringkasan & kartu mata kuliah
│   ├── halaman_mata_kuliah.py  # Pilih deck dan cara berlatih
│   ├── opsi_latihan.py         # OpsiLatihan: mode, timer, penilai esai
│   ├── tab_deck.py             # Kelola deck per mata kuliah, form soal 3 tipe & JSON I/O
│   ├── tab_stats.py            # Statistik, kartu tersulit, ekspor & pengingat
│   ├── tab_study.py            # Kuis: timer, skor, umpan balik langsung, rekap
│   └── tema.py                 # Warna, font, ikon, dan komponen tampilan bersama
├── models/
│   ├── __init__.py
│   ├── dataclasses.py          # KataKunci, Rubrik, HasilJawaban, ReviewLog (frozen)
│   ├── deck.py                 # Card, Deck (dengan mata_kuliah)
│   ├── pengguna.py             # Pengguna (hash password PBKDF2)
│   └── question.py             # Question, MultipleChoice, TrueFalse, ShortEssay, GraderProtocol
├── scheduler/
│   ├── __init__.py
│   ├── base.py                 # Scheduler (abstract)
│   └── strategies.py           # SM2Scheduler, CramScheduler
├── services/
│   ├── __init__.py
│   ├── analytics.py            # AnalyticsService
│   ├── auth.py                 # AuthService (daftar, masuk, keluar)
│   ├── notifier.py             # Notifier, ConsoleNotifier, WhatsAppNotifier, ReminderService
│   └── study_session.py        # StudySession
├── storage/
│   ├── __init__.py
│   ├── repository.py           # Repository (SQLite)
│   ├── schema.sql
│   └── seed.py                 # Data deck contoh
├── tests/
│   ├── __init__.py
│   ├── test_auth.py
│   ├── test_grader.py
│   ├── test_models.py
│   ├── test_scheduler.py
│   └── test_storage.py
├── utils/
│   ├── __init__.py
│   ├── exceptions.py           # Custom exception (BagBugBagError dan turunannya)
│   └── file_handler.py         # Ekspor/impor JSON, ekspor CSV, dan log aktivitas
├── .gitignore
├── demo_simulasi.py            # Simulasi otomatis end-to-end
├── main.py                     # Entry point utama (GUI Tkinter default, mendukung --cli)
├── README.md
└── requirements.txt
```

## UML Class Diagram

![UML Class Diagram BagBugBag](docs/uml_class_diagram.png)

Diagram inti terbagi ke dalam empat package utama:

- **models**: `Question` (abstract) diturunkan menjadi `MultipleChoice`, `TrueFalse`, dan `ShortEssay`. `ShortEssay` memiliki `Rubrik` yang berisi kumpulan `KataKunci`. `Card` membungkus satu `Question`, dan `Deck` menyimpan kumpulan `Card`.
- **grader**: `Grader` (abstract) diimplementasikan oleh `KeywordGrader`, `TfidfGrader`, dan `CombinedGrader`. `CombinedGrader` memakai `KeywordGrader` dan `TfidfGrader` sekaligus. Semua grader memenuhi kontrak `GraderProtocol` yang dipakai `ShortEssay`.
- **scheduler**: `Scheduler` (abstract) diimplementasikan oleh `SM2Scheduler`, lalu `CramScheduler` diturunkan dari `SM2Scheduler`.
- **services**: `StudySession` menghubungkan `Deck`, `Scheduler`, dan `Grader`, lalu menghasilkan `HasilJawaban` dan `ReviewLog` untuk setiap kartu yang dijawab.

Seluruh logika inti tersebut terintegrasi dengan **storage** (`Repository` SQLite), **utils** (hierarki `BagBugBagError` & `file_handler`), serta lapisan **gui** (`BagBugBagApp` turunan `ctk.CTk`; halaman-halamannya turunan `ctk.CTkFrame`). Catatan: gambar UML di `docs/` belum memuat kelas baru hasil revisi (`Pengguna`, `AuthService`, `OpsiLatihan`, dan halaman GUI baru).

## Fitur Utama

- **Akun per Mahasiswa:** Daftar dan masuk dengan username & password. Akun baru langsung berisi contoh soal OOP, Kecerdasan Artifisial, dan Struktur Data.
- **Kuis Adaptif (`TabStudy` & CLI):** Pilihan Ganda, Benar/Salah, dan Esai Singkat; mode Ulangan Terjadwal (SM-2), Latihan Acak, atau Persiapan Ujian (Cram); timer per soal; penilai esai Gabungan, Kata Kunci, atau TF-IDF.
- **Kelola Deck & Bank Soal (`TabDeck`):** Manajemen Deck dan Kartu, form tambah soal dinamis sesuai tipe soal, rubrik kata kunci berbobot, serta impor/ekspor Deck dalam format `JSON`.
- **Statistik, Ekspor & Pengingat (`TabStats`):** Ringkasan KPI global, akurasi per Deck, Top 5 kartu tersulit, ekspor riwayat ke `CSV` / ringkasan ke `JSON`, serta pengingat harian melalui `ReminderService` (`WhatsAppNotifier` dengan fallback otomatis ke `ConsoleNotifier`).

## Prasyarat & Instalasi

- **Versi Python:** Disarankan **Python 3.12 atau 3.13** agar instalasi `scikit-learn` berjalan stabil
- **GUI:** `tkinter` (bawaan Python di Windows/macOS; di Linux pasang `python3-tk`) + `customtkinter` dan `pillow` dari `requirements.txt`.

### Setup Lingkungan Kerja (Windows PowerShell)

```powershell
# 1. Buat dan aktifkan virtual environment
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1

# 2. Instal dependensi
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# 3. Verifikasi mesin AI Grader & Tkinter
python -c "from grader import TfidfGrader; print('Mode Grader:', TfidfGrader().mode_mesin)"
python -c "import tkinter as tk; print('Tkinter OK:', tk.TkVersion)"
```

## Cara Menjalankan

```powershell
# Menjalankan aplikasi GUI (mode utama, mulai dari halaman masuk)
python main.py

# Menjalankan aplikasi mode CLI (terminal interaktif, tanpa akun)
python main.py --cli

# Menjalankan simulasi otomatis end-to-end
python demo_simulasi.py

# Menjalankan seluruh unit test (32 skenario pengujian)
python -m unittest discover -s tests -v
```

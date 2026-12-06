# BagBugBag: Adaptive Learning Application

Aplikasi desktop Python berbasis Pemrograman Berorientasi Objek (OOP) untuk membantu mahasiswa belajar secara terarah melalui penjadwalan adaptif **SuperMemo SM-2**, **Cram Mode**, penilaian jawaban esai singkat otomatis berbasis **Rubrik Kata Kunci + TF-IDF Cosine Similarity**, penyimpanan permanen **SQLite**, serta antarmuka grafis **Tkinter**.

## Pembagian Modul Tim

### Checkpoint 1 — Core OOP & CLI (Minggu ke-14)

- **Anggota 1 (Muhammad Ibnu Reza - 25032014031):** `models/`, `utils/exceptions.py`, `tests/test_models.py`
- **Anggota 2 (Farell Edward Surya Muler - 25032014039):** `grader/`, `scheduler/`, `services/study_session.py`, `tests/test_grader.py`, `tests/test_scheduler.py`
- **Anggota 3 (Randika Aria Baskara - 25032014075):** `storage/`, `utils/file_handler.py`, `services/analytics.py`, `services/notifier.py`, `main.py`, `demo_simulasi.py`, `tests/test_storage.py`

### Checkpoint 2 — GUI Tkinter & Integrasi (Minggu ke-15)

- **Muhammad Ibnu Reza (25032014031):** `storage/repository.py` (`hapus_kartu()`), `gui/__init__.py`, `gui/app.py`, `gui/tab_stats.py`, pembaruan `main.py` (`feat/gui-app-stats`)
- **Farell Edward Surya Muler (25032014039):** perbaikan `due_date` eksplisit pada `tests/test_scheduler.py`, `gui/tab_study.py` (`feat/gui-study`)
- **Randika Aria Baskara (25032014075):** `gui/tab_deck.py` (`feat/gui-deck`)

## Struktur Folder

```text
BagBugBag/
├── docs/
│   └── uml_class_diagram.png   # Diagram kelas UML
├── grader/
│   ├── __init__.py
│   ├── base.py                 # Grader (abstract)
│   └── strategies.py           # KeywordGrader, TfidfGrader, CombinedGrader
├── gui/
│   ├── __init__.py
│   ├── app.py                  # BagBugBagApp (Main Window & ttk.Notebook)
│   ├── tab_deck.py             # Tab Kelola Deck, Form Soal 3 Tipe & JSON I/O
│   ├── tab_stats.py            # Tab Statistik, Kartu Tersulit, Ekspor & Pengingat
│   └── tab_study.py            # Tab Sesi Belajar Interaktif (SM-2/Cram + Grader)
├── models/
│   ├── __init__.py
│   ├── dataclasses.py          # KataKunci, Rubrik, HasilJawaban, ReviewLog (frozen)
│   ├── deck.py                 # Card, Deck
│   └── question.py             # Question, MultipleChoice, TrueFalse, ShortEssay, GraderProtocol
├── scheduler/
│   ├── __init__.py
│   ├── base.py                 # Scheduler (abstract)
│   └── strategies.py           # SM2Scheduler, CramScheduler
├── services/
│   ├── __init__.py
│   ├── analytics.py            # AnalyticsService
│   ├── notifier.py             # Notifier, ConsoleNotifier, WhatsAppNotifier, ReminderService
│   └── study_session.py        # StudySession
├── storage/
│   ├── __init__.py
│   ├── repository.py           # Repository (SQLite)
│   ├── schema.sql
│   └── seed.py                 # Data deck contoh
├── tests/
│   ├── __init__.py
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

Seluruh logika inti tersebut terintegrasi dengan **storage** (`Repository` SQLite), **utils** (hierarki `BagBugBagError` & `file_handler`), serta lapisan **gui** (`BagBugBagApp` dengan tiga tab turunan `ttk.Frame`: `TabStudy`, `TabDeck`, dan `TabStats`).

## Fitur Utama

- **Sesi Belajar Adaptif (`TabStudy` & CLI):** Mendukung Pilihan Ganda, Benar/Salah, dan Esai Singkat dengan pilihan jadwal `SM-2 Standar` atau `Cram Mode` serta strategi penilai esai (`Combined`, `Keyword Only`, `TF-IDF Only`).
- **Kelola Deck & Bank Soal (`TabDeck`):** Manajemen Deck dan Kartu, form tambah soal dinamis sesuai tipe soal, rubrik kata kunci berbobot, serta impor/ekspor Deck dalam format `JSON`.
- **Statistik, Ekspor & Pengingat (`TabStats`):** Ringkasan KPI global, akurasi per Deck, Top 5 kartu tersulit, ekspor riwayat ke `CSV` / ringkasan ke `JSON`, serta pengingat harian melalui `ReminderService` (`WhatsAppNotifier` dengan fallback otomatis ke `ConsoleNotifier`).

## Prasyarat & Instalasi

- **Versi Python:** Disarankan **Python 3.12 atau 3.13** agar instalasi `scikit-learn` berjalan stabil dan seragam di seluruh perangkat tim (hindari Python 3.14 bila _prebuilt wheel_ belum tersedia).
- **GUI:** `tkinter` (bawaan instalasi standar Python di Windows/macOS; di Linux pasang `python3-tk`).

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

> File database lokal (`*.db`) dan kredensial (`.env`) dikecualikan lewat `.gitignore`. Database SQLite (`data/bagbugbag.db`) beserta data soal contoh akan dibuat otomatis saat aplikasi pertama kali dijalankan.

## Cara Menjalankan

```powershell
# Menjalankan aplikasi GUI Tkinter (mode utama)
python main.py

# Menjalankan aplikasi mode CLI (terminal interaktif)
python main.py --cli

# Menjalankan simulasi otomatis end-to-end
python demo_simulasi.py

# Menjalankan seluruh unit test (24 skenario pengujian)
python -m unittest discover -s tests -v
```

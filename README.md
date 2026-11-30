# BagBugBag: Adaptive Learning Application

Aplikasi desktop Python berbasis Pemrograman Berorientasi Objek (OOP) untuk membantu mahasiswa belajar secara terarah melalui penjadwalan adaptif **SuperMemo SM-2**, **Cram Mode**, serta penilaian jawaban esai singkat otomatis berbasis **Rubrik Kata Kunci + TF-IDF Cosine Similarity**.

## Pembagian Modul Tim
- **Anggota 1 (Muhammad Ibnu Reza - 25032014031):** `models/`, `utils/exceptions.py`, `tests/test_models.py`
- **Anggota 2 (Farell Edward Surya Muler - 25032014039):** `grader/`, `scheduler/`, `services/study_session.py`, `tests/test_grader.py`, `tests/test_scheduler.py`
- **Anggota 3 (Randika Aria Baskara - 25032014075):** `storage/`, `utils/file_handler.py`, `services/analytics.py`, `services/notifier.py`, `main.py`, `demo_simulasi.py`, `tests/test_storage.py`

## Struktur Folder

```text
BagBugBag/
├── docs/
│   └── uml_class_diagram.png   # Diagram kelas UML
├── grader/
│   ├── __init__.py
│   ├── base.py                 # Grader (abstract)
│   └── strategies.py           # KeywordGrader, TfidfGrader, CombinedGrader
├── models/
│   ├── __init__.py
│   ├── dataclasses.py          # KataKunci, Rubrik, HasilJawaban, ReviewLog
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
│   └── file_handler.py         # Ekspor/impor JSON dan CSV
├── .gitignore
├── demo_simulasi.py
├── main.py
├── README.md
└── requirements.txt
```

## UML Class Diagram

![UML Class Diagram BagBugBag](docs/uml_class_diagram.png)

Diagram terbagi ke dalam empat package:

- **models**: `Question` (abstract) diturunkan menjadi `MultipleChoice`, `TrueFalse`, dan `ShortEssay`. `ShortEssay` memiliki `Rubrik` yang berisi kumpulan `KataKunci`. `Card` membungkus satu `Question`, dan `Deck` menyimpan kumpulan `Card`.
- **grader**: `Grader` (abstract) diimplementasikan oleh `KeywordGrader`, `TfidfGrader`, dan `CombinedGrader`. `CombinedGrader` memakai `KeywordGrader` dan `TfidfGrader` sekaligus. Semua grader memenuhi kontrak `GraderProtocol` yang dipakai `ShortEssay`.
- **scheduler**: `Scheduler` (abstract) diimplementasikan oleh `SM2Scheduler`, lalu `CramScheduler` diturunkan dari `SM2Scheduler`.
- **services**: `StudySession` menghubungkan `Deck`, `Scheduler`, dan `Grader`, lalu menghasilkan `HasilJawaban` dan `ReviewLog` untuk setiap kartu yang dijawab.

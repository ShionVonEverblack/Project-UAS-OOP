<div align="center">

# 🎒 BagBugBag

### Belajar lebih cerdas, ulangi tepat sebelum lupa.

Aplikasi desktop Python untuk berlatih soal dengan **jadwal ulang adaptif (SM-2)**, **esai dinilai otomatis**, dan **statistik belajar** per mahasiswa.

![Python](https://img.shields.io/badge/Python-3.12%20%7C%203.13-3776AB?logo=python&logoColor=white)
![GUI](https://img.shields.io/badge/GUI-CustomTkinter-1F6FEB)
![Database](https://img.shields.io/badge/Database-SQLite-003B57?logo=sqlite&logoColor=white)
![Penilai](https://img.shields.io/badge/Penilai%20esai-Rubrik%20%2B%20TF--IDF-E2C16B)
![Tests](https://img.shields.io/badge/tests-32%20lulus-2EA043)

[Fitur](#-fitur-utama) · [Mulai Cepat](#-mulai-cepat) · [**Panduan Penggunaan**](#-panduan-penggunaan) · [Tanya Jawab](#-tanya-jawab--pemecahan-masalah) · [Untuk Pengembang](#-untuk-pengembang) · [Dokumentasi AI](#-dokumentasi-penggunaan-ai)

</div>

---

## ✨ Kenapa BagBugBag?

Kita biasanya belajar dengan membaca ulang catatan, padahal otak lupa mengikuti pola tertentu. BagBugBag memakai algoritma **SuperMemo SM-2** untuk memunculkan kembali sebuah soal tepat ketika kamu hampir lupa. Soal yang sudah kamu kuasai muncul makin jarang, soal yang masih sulit muncul lebih sering. Esai singkat pun langsung dinilai dan kamu tahu **konsep mana yang sudah dan belum kamu sebut**.

<!--
Aktifkan bagian ini setelah file gambarnya kamu taruh di docs/screenshots/
(hapus tanda komentar pembuka dan penutup).

## 🖼️ Tampilan Aplikasi

| Masuk | Beranda |
|:---:|:---:|
| ![Halaman masuk](docs/screenshots/01-masuk.png) | ![Beranda](docs/screenshots/02-beranda.png) |
| **Pilih cara berlatih** | **Kuis** |
| ![Mata kuliah](docs/screenshots/03-mata-kuliah.png) | ![Kuis](docs/screenshots/04-kuis.png) |
| **Kelola soal** | **Statistik** |
| ![Kelola soal](docs/screenshots/05-kelola-soal.png) | ![Statistik](docs/screenshots/06-statistik.png) |
-->

## 🚀 Fitur Utama

| | Fitur | Keterangan |
|---|---|---|
| 👤 | **Akun per mahasiswa** | Daftar dan masuk dengan username dan password. Password disimpan sebagai hash PBKDF2, dan tiap akun hanya melihat deck serta riwayat miliknya. Akun baru langsung berisi contoh soal. |
| 📚 | **Mata kuliah & deck** | Soal dikelompokkan per mata kuliah, lengkap dengan ikon dan warna aksen. |
| 🧠 | **Jadwal ulang adaptif (SM-2)** | Setiap jawaban menentukan kapan kartu itu muncul lagi: besok, beberapa hari lagi, atau minggu depan. |
| 🔀 | **Tiga cara berlatih** | Ulangan Terjadwal, Latihan Acak, dan Persiapan Ujian (Cram Mode). |
| ⏱️ | **Kuis berwaktu** | Batas waktu per soal 30 detik, 60 detik, 2 menit, atau tanpa batas. |
| ✍️ | **Tiga tipe soal** | Pilihan Ganda, Benar/Salah, dan Esai Singkat. |
| 🤖 | **Esai dinilai otomatis** | Rubrik kata kunci berbobot digabung dengan kemiripan makna TF-IDF Cosine Similarity. |
| 💬 | **Umpan balik jelas** | Skor, konsep yang sudah dan belum disebut, contoh jawaban, dan kapan kartu muncul lagi. |
| 📊 | **Statistik belajar** | Akurasi per deck, kartu tersulit, ekspor CSV/JSON, dan pengingat harian. |
| 📦 | **Impor dan ekspor deck** | Bagikan bank soal ke teman lewat file JSON. |

## ⚡ Mulai Cepat

**Prasyarat:** Python **3.12 atau 3.13** (disarankan agar `scikit-learn` terpasang stabil). Di Windows dan macOS `tkinter` sudah bawaan Python. Di Linux pasang dulu `sudo apt install python3-tk`.

<details open>
<summary><b>Windows (PowerShell)</b></summary>

```powershell
git clone https://github.com/ShionVonEverblack/Project-UAS-OOP.git
cd Project-UAS-OOP

py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -r requirements.txt

python main.py
```

</details>

<details>
<summary><b>macOS / Linux</b></summary>

```bash
git clone https://github.com/ShionVonEverblack/Project-UAS-OOP.git
cd Project-UAS-OOP

python3 -m venv .venv
source .venv/bin/activate

python -m pip install --upgrade pip
python -m pip install -r requirements.txt

python main.py
```

</details>

Setelah jendela terbuka, daftar akun baru dan kamu langsung bisa berlatih. Langkah lengkapnya ada di panduan berikut.

---

## 📖 Panduan Penggunaan

### 1. Daftar dan masuk

1. Jalankan `python main.py`. Halaman pertama adalah **Masuk**.
2. Belum punya akun? Pilih tab **Daftar**, lalu isi nama lengkap, username, password, dan konfirmasi password.
   - Username 3 sampai 20 karakter, hanya huruf, angka, dan garis bawah (`_`). Huruf besar otomatis diubah jadi kecil.
   - Password minimal 6 karakter. Ikon mata di samping kolom password menampilkan atau menyembunyikan isinya.
3. Akun baru otomatis berisi **contoh deck** (Pemrograman Berorientasi Objek, Kecerdasan Artifisial, Struktur Data & Algoritma), jadi aplikasi tidak kosong.
4. Untuk berhenti, klik **Keluar** di sidebar kiri.

### 2. Mengenal Beranda

Setelah masuk, kamu berada di **Beranda**. Navigasi ada di sidebar kiri: **Beranda**, **Kelola Soal**, dan **Statistik**.

- **Kartu ringkasan** menampilkan *Jatuh tempo hari ini*, *Total soal*, *Akurasi*, dan *Jawaban terkumpul*.
- **Banner "Waktunya mengulang"** menunjukkan deck yang kartunya sudah jatuh tempo. Klik **Mulai Ulangan** untuk langsung berlatih. Bila tidak ada yang jatuh tempo, banner berganti menjadi "Tidak ada kartu yang jatuh tempo".
- **Kartu mata kuliah** menampilkan jumlah deck, jumlah soal, lencana "jatuh tempo", dan bar kemajuan belajar. Klik salah satunya untuk masuk.
- Kartu **Tambah mata kuliah** membuka dialog pembuatan deck baru.

### 3. Memilih cara berlatih

Di halaman mata kuliah, atur dulu cara berlatihmu, lalu klik tombol **Mulai** di deck yang diinginkan (angka di dalam kurung adalah jumlah soal yang akan keluar).

| Mode | Soal yang keluar | Cocok untuk |
|---|---|---|
| **Ulangan Terjadwal** | Hanya kartu yang jatuh tempo hari ini, dijadwalkan ulang dengan SM-2 | Rutinitas harian |
| **Latihan Acak** | Semua soal di deck, urutan acak | Latihan bebas kapan saja |
| **Persiapan Ujian** | Semua soal diacak dan diulang padat sampai tanggal ujian (Cram Mode, target 3 kali tinjauan) | Belajar menjelang ujian |

- **Tgl ujian** muncul khusus di mode Persiapan Ujian. Tulis dengan format `YYYY-MM-DD`, misalnya `2026-12-20`. Isian awalnya adalah 7 hari dari hari ini.
- **Waktu per soal:** pilih *Tanpa batas*, *30 dtk*, *60 dtk*, atau *2 mnt*.
- **Penilai esai:** *Gabungan (Rubrik + TF-IDF)* paling direkomendasikan. *Kata Kunci Saja* hanya mencocokkan kata kunci, sedangkan *TF-IDF Saja* hanya membandingkan kemiripan teks dengan jawaban acuan.

> Muncul pesan "Tidak ada kartu yang jatuh tempo"? Artinya semua kartu sudah terjadwal untuk hari lain. Pilih **Latihan Acak** untuk tetap berlatih.

### 4. Mengerjakan kuis

Saat kuis dimulai, sidebar disembunyikan supaya kamu fokus. Bagian atas layar menampilkan nomor soal, bar kemajuan, timer, dan jumlah jawaban benar.

**Cara menjawab**

| Tipe soal | Cara menjawab |
|---|---|
| **Pilihan Ganda** | Klik salah satu opsi, atau tekan huruf **A**, **B**, **C**, **D** di keyboard |
| **Benar/Salah** | Klik tombol **Benar** atau **Salah** |
| **Esai Singkat** | Ketik jawaban dengan kalimatmu sendiri, lalu klik **Kirim Jawaban** atau tekan **Ctrl + Enter** |

**Pintasan keyboard**

| Tombol | Fungsi |
|---|---|
| `A` `B` `C` `D` | Memilih opsi pada soal Pilihan Ganda |
| `Ctrl` + `Enter` | Mengirim jawaban esai |
| `Enter` | Pindah ke soal berikutnya setelah menjawab |

**Setelah menjawab**, muncul panel umpan balik:

- **Hijau** berarti benar, **merah** berarti belum tepat. Pada soal pilihan, opsi yang benar ditandai hijau dan pilihanmu yang salah ditandai merah.
- **Skor** 0 sampai 100. Untuk esai, skor 60 ke atas dihitung benar.
- **Konsep yang sudah kamu sebut** dan **konsep yang belum disebut** (khusus esai), ditambah **contoh jawaban**.
- **Rekomendasi jadwal ulang**, misalnya "kartu ini akan muncul lagi besok (09-12-2026)".

Skor diterjemahkan ke jadwal ulang seperti ini:

| Skor | Kualitas SM-2 | Artinya |
|---|---|---|
| 90 – 100 | 5 | Sangat lancar, jarak ulang melebar jauh |
| 75 – 89 | 4 | Lancar |
| 60 – 74 | 3 | Benar tapi masih ragu |
| 40 – 59 | 2 | Kurang tepat, kartu cepat muncul lagi |
| 20 – 39 | 1 | Hampir lupa |
| 0 – 19 | 0 | Tidak ingat, muncul lagi besok |

> ⏱️ **Waktu habis** dianggap salah (kualitas 0) dan soal berpindah ke tahap umpan balik.

Klik **Soal Berikutnya** atau tekan **Enter** untuk lanjut. Di soal terakhir tombolnya menjadi **Lihat Hasil**.

**Hasil sesi** menampilkan persentase jawaban benar, jumlah benar, rata-rata skor, durasi, dan ringkasan tiap soal beserta skornya. Dari sana kamu bisa memilih **Ulangi Latihan** atau **Selesai**.

Mau berhenti di tengah jalan? Klik **Keluar** di bar atas kuis (sebelah kiri). Jawaban yang sudah kamu kirim tetap tersimpan.

### 5. Mengelola soal sendiri

Buka **Kelola Soal** di sidebar untuk membuat bank soalmu.

**Membuat deck**
1. Klik **Deck Baru**.
2. Pilih mata kuliah yang sudah ada atau ketik nama mata kuliah baru, lalu isi nama deck (misalnya `Bab 3 Inheritance`) dan deskripsi.
3. Klik **Simpan**. Deck muncul di daftar kiri, dikelompokkan per mata kuliah.

**Menambah soal**
1. Pilih deck di daftar kiri.
2. Di panel **Tambah Soal Baru**, pilih **Tipe Soal**, isi **Topik**, **Pertanyaan**, dan **Kesulitan** (1 sampai 5).
3. Isi bagian khusus tiap tipe:

   | Tipe | Yang diisi |
   |---|---|
   | Pilihan Ganda | Opsi A sampai C (Opsi D opsional) dan **Kunci Benar** |
   | Benar/Salah | Kunci pernyataan: Benar atau Salah |
   | Esai Singkat | **Jawaban acuan** dan **kata kunci rubrik** dengan format `kata:bobot` dipisah koma |

4. Klik **Simpan Soal ke Deck**.

Contoh kata kunci rubrik untuk soal enkapsulasi:

```text
enkapsulasi:0.6, setter:0.4
```

Bobot yang tidak ditulis dianggap `1.0`. Makin besar bobot, makin berpengaruh kata itu pada skor esai.

**Menghapus dan berbagi**
- **Hapus Kartu Terpilih** dan **Hapus Deck** selalu meminta konfirmasi dulu.
- **Ekspor JSON** menyimpan deck terpilih ke file. **Impor JSON** memuat file hasil ekspor, jadi kamu bisa bertukar bank soal dengan temanmu.

### 6. Membaca statistik

Buka **Statistik** untuk melihat perkembanganmu.

- **Ringkasan global:** Total Deck, Total Kartu, Total Review, Akurasi Global, dan Rata-rata Skor.
- **Performa per deck:** klik satu baris untuk melihat **5 kartu tersulit** di deck itu.
- **Muat Ulang** memperbarui angka.
- **Ekspor Riwayat (CSV)** dan **Ekspor Ringkasan (JSON)** menyimpan data belajarmu untuk dibuka di Excel atau dilampirkan ke laporan.
- **Cek & Kirim Pengingat Harian** menyusun pengingat berisi jumlah kartu yang perlu diulang. Pesan dikirim lewat WhatsApp bila sudah dikonfigurasi, dan bila belum, pesannya ditampilkan langsung di aplikasi.

### 7. Tips agar belajarmu efektif

1. **Buka Beranda setiap hari** dan selesaikan kartu yang jatuh tempo. Sedikit tapi rutin mengalahkan belajar sekaligus.
2. **Jawab dari ingatan dulu**, jangan menebak cepat-cepatan. Skor yang jujur membuat jadwal ulangnya tepat.
3. **Tulis esai dengan istilah kunci.** Lihat daftar "konsep yang belum disebut" setelah menjawab, lalu baca contoh jawabannya.
4. **Pakai Persiapan Ujian** satu sampai dua minggu sebelum ujian untuk pengulangan padat.
5. **Buat soal dari catatan kuliahmu sendiri.** Menyusun pertanyaan adalah bentuk belajar juga.

---

## 🙋 Tanya Jawab & Pemecahan Masalah

<details>
<summary><b>Muncul error <code>No module named 'tkinter'</code></b></summary>

Di Linux jalankan `sudo apt install python3-tk`. Di Windows dan macOS, pasang ulang Python dari python.org dan pastikan komponen *tcl/tk* ikut terpasang.

</details>

<details>
<summary><b>Instalasi <code>scikit-learn</code> gagal</b></summary>

Pakai Python 3.12 atau 3.13. Versi yang terlalu baru kadang belum punya paket siap pakai. Jika `scikit-learn` tidak terpasang, penilai TF-IDF memakai perhitungan cadangan (`fallback-manual`), jadi aplikasi tetap berjalan.

</details>

<details>
<summary><b>Lupa password</b></summary>

Belum ada fitur reset password. Kamu bisa membuat akun baru, atau mulai dari nol dengan menghapus file `data/bagbugbag.db` (**semua akun dan riwayat belajar akan hilang**).

</details>

<details>
<summary><b>Di mana data disimpan? Bagaimana mencadangkannya?</b></summary>

Semua data tersimpan di satu file SQLite: `data/bagbugbag.db`. Folder `data/` dibuat otomatis dan tidak ikut ke Git. Untuk mencadangkan, salin file itu ke tempat lain.

</details>

<details>
<summary><b>Pengingat WhatsApp tidak terkirim</b></summary>

Pengiriman WhatsApp butuh tiga variabel lingkungan: `BAGBUGBAG_WA_TARGET`, `BAGBUGBAG_WA_ENDPOINT`, dan `BAGBUGBAG_WA_TOKEN`. Tanpa ketiganya aplikasi tetap menampilkan isi pengingat di layar.

</details>

<details>
<summary><b>Teks atau tabel terlihat terlalu kecil atau terpotong</b></summary>

Perbesar jendela aplikasi. Ukuran minimumnya sudah dibatasi, tetapi layar dengan skala tampilan Windows di atas 125% terasa lebih lega bila jendela dimaksimalkan.

</details>

---

## 🛠️ Untuk Pengembang

### Menjalankan mode lain

```bash
python main.py --cli          # mode terminal interaktif (tanpa akun)
python demo_simulasi.py       # simulasi otomatis end-to-end
python -m unittest discover -s tests -v   # 32 skenario pengujian
```

### Struktur folder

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
├── main.py                     # Entry point utama (GUI default, mendukung --cli)
├── README.md
└── requirements.txt
```

### Arsitektur dan UML

![UML Class Diagram BagBugBag](docs/uml_class_diagram.png)

Arsitektur aplikasi terbagi ke dalam tujuh package utama:

- **models**: `Question` (abstract) diturunkan menjadi `MultipleChoice`, `TrueFalse`, dan `ShortEssay`. `ShortEssay` memiliki `Rubrik` berisi kumpulan `KataKunci`. `Card` membungkus satu `Question` beserta state SM-2, `Deck` menyimpan kumpulan `Card` berdasarkan `mata_kuliah`, serta `Pengguna` mengelola kredensial akun (hash PBKDF2) bersama DTO `HasilJawaban` dan `ReviewLog`.
- **grader**: `Grader` (abstract) diimplementasikan oleh `KeywordGrader`, `TfidfGrader`, dan `CombinedGrader` (kombinasi keduanya), serta memenuhi kontrak `GraderProtocol` yang dipakai `ShortEssay`.
- **scheduler**: `Scheduler` (abstract) diimplementasikan oleh `SM2Scheduler`, lalu `CramScheduler` diturunkan dari `SM2Scheduler`.
- **services**: `AuthService` mengelola pendaftaran, masuk, dan isolasi data akun; `StudySession` menghubungkan `Deck`, `Scheduler`, dan `Grader`; `AnalyticsService` menghitung performa belajar; dan `ReminderService` mengirimkan pengingat lewat `Notifier` (`WhatsAppNotifier` / `ConsoleNotifier`).
- **storage & utils**: `Repository` menangani persistensi SQLite per pengguna, sementara `utils` menyediakan hierarki exception `BagBugBagError` (10 subclass domain) dan `file_handler` untuk ekspor/impor JSON, CSV, serta log aktivitas.
- **gui**: `BagBugBagApp` (`ctk.CTk`) dan `KerangkaUtama` mengatur autentikasi (`HalamanMasuk`) serta alur belajar adaptif (`HalamanBeranda`, `HalamanMataKuliah`, `OpsiLatihan`, `TabStudy`, `TabDeck`, `TabStats`, dan `PilihanSegmen`).

---

## 👥 Tim Pengembang

| Anggota | NIM | Checkpoint 1: Core OOP & CLI | Checkpoint 2: GUI & Integrasi |
|---|---|---|---|
| **Muhammad Ibnu Reza** | 25032014031 | `models/`, `utils/exceptions.py`, `tests/test_models.py` | `storage/repository.py` (`hapus_kartu()`), `gui/__init__.py`, `gui/app.py`, `gui/tab_stats.py`, pembaruan `main.py` (`feat/gui-app-stats`) |
| **Farell Edward Surya Muler** | 25032014039 | `grader/`, `scheduler/`, `services/study_session.py`, `tests/test_grader.py`, `tests/test_scheduler.py` | perbaikan `due_date` eksplisit pada `tests/test_scheduler.py`, `gui/tab_study.py` (`feat/gui-study`) |
| **Randika Aria Baskara** | 25032014075 | `storage/`, `utils/file_handler.py`, `services/analytics.py`, `services/notifier.py`, `main.py`, `demo_simulasi.py`, `tests/test_storage.py` | `gui/tab_deck.py` (`feat/gui-deck`) |

### Revisi setelah Checkpoint 2 (saran dosen)

Berdasarkan masukan presentasi Checkpoint 2, GUI dirombak memakai CustomTkinter:

- Halaman **masuk & daftar akun** (`HalamanMasuk`, `AuthService`, `Pengguna`). Password disimpan sebagai hash PBKDF2, dan tiap akun hanya melihat deck serta riwayat miliknya.
- **Beranda** berisi ringkasan, ajakan mengulang kartu yang jatuh tempo, dan kartu **mata kuliah** dengan ikon (`HalamanBeranda`).
- Halaman **mata kuliah** untuk memilih deck dan cara berlatih: Ulangan Terjadwal (SM-2), Latihan Acak, atau Persiapan Ujian (Cram), plus batas waktu per soal (`HalamanMataKuliah`, `OpsiLatihan`).
- **Kuis** satu soal per layar dengan timer, skor, umpan balik benar/salah langsung, rekomendasi jadwal ulang, dan rekap akhir (`TabStudy`).

---

## 🤖 Dokumentasi Penggunaan AI

Kelompok kami menggunakan AI sebagai alat bantu selama pengerjaan project, sesuai ketentuan penggunaan AI pada panduan. Rincian tools dan bagian yang dibantu adalah sebagai berikut.

| No | Tools AI | Bagian project yang dibantu | Bentuk bantuan |
| :---: | :--- | :--- | :--- |
| 1 | **Gemini** | Brainstorming ide dan fitur aplikasi | Menjajaki ide awal dan alternatif fitur sebelum ide dipilih dan diajukan. |
| | | Rancangan struktur folder dan package | Merancang struktur folder project. |
| | | Penanganan error pada kode | Membantu menelusuri penyebab error dan mengusulkan perbaikan saat pengembangan. |
| 2 | **Claude** | Dokumentasi sejak awal project | Membantu menyusun dokumentasi proses pengembangan. |
| | | Proposal dan laporan | Membantu merevisi proposal ide dan laporan kemajuan yang sudah dibuat oleh anggota sebelumnya. |
| | | Audit laporan | Memeriksa kesesuaian laporan dengan panduan dan dengan kode di repository. |

---

<div align="center">

Dibuat untuk Project UAS Pemrograman Berorientasi Objek · Universitas Negeri Surabaya

Ikon oleh [Tabler Icons](https://tabler.io/icons) (lisensi MIT)

</div>

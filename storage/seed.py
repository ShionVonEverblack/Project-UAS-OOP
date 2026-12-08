from __future__ import annotations

from models import Deck, KataKunci, MultipleChoice, Rubrik, ShortEssay, TrueFalse
from storage.repository import Repository

MK_PBO = "Pemrograman Berorientasi Objek"
MK_AI = "Kecerdasan Artifisial"
MK_SDA = "Struktur Data & Algoritma"


def buat_deck_contoh() -> list[Deck]:
    deck_pbo = Deck(
        nama="Konsep Inti OOP",
        deskripsi="Empat pilar OOP Python, dataclass, dan relasi antar kelas.",
        deck_id="deck-pbo",
        mata_kuliah=MK_PBO,
    )
    deck_pbo.tambah_soal(
        MultipleChoice(
            teks="Dekorator standar Python untuk mendefinisikan method wajib pada ABC adalah?",
            opsi={
                "A": "@staticmethod",
                "B": "@abstractmethod",
                "C": "@classmethod",
                "D": "@property",
            },
            kunci_jawaban="B",
            topik="Abstraction",
            tingkat_kesulitan=1,
            id_soal="pbo-mc-1",
        ),
        card_id="card-pbo-1",
    )
    deck_pbo.tambah_soal(
        TrueFalse(
            teks="Relasi Composition berarti objek bagian ikut hilang jika objek induk dihapus.",
            kunci_jawaban=True,
            topik="Class Relationship",
            tingkat_kesulitan=1,
            id_soal="pbo-tf-1",
        ),
        card_id="card-pbo-2",
    )
    deck_pbo.tambah_soal(
        ShortEssay(
            teks="Jelaskan tujuan enkapsulasi dan cara penerapannya di Python.",
            rubrik=Rubrik(
                jawaban_acuan=(
                    "Enkapsulasi menyembunyikan data internal objek dengan atribut privat "
                    "dan mengontrol aksesnya melalui property getter serta setter."
                ),
                kata_kunci=(
                    KataKunci("menyembunyikan data", 0.4),
                    KataKunci("privat", 0.2),
                    KataKunci("property", 0.2),
                    KataKunci("setter", 0.2),
                ),
            ),
            topik="Encapsulation",
            tingkat_kesulitan=2,
            id_soal="pbo-es-1",
        ),
        card_id="card-pbo-3",
    )
    deck_pbo.tambah_soal(
        ShortEssay(
            teks="Apa manfaat polimorfisme dalam desain program berorientasi objek?",
            rubrik=Rubrik(
                jawaban_acuan=(
                    "Polimorfisme memungkinkan objek dari kelas berbeda dipanggil melalui "
                    "antarmuka atau method yang sama sehingga kode lebih fleksibel."
                ),
                kata_kunci=(
                    KataKunci("method yang sama", 0.4),
                    KataKunci("kelas berbeda", 0.3),
                    KataKunci("fleksibel", 0.3),
                ),
            ),
            topik="Polymorphism",
            tingkat_kesulitan=2,
            id_soal="pbo-es-2",
        ),
        card_id="card-pbo-4",
    )
    deck_pbo.tambah_soal(
        MultipleChoice(
            teks="Atribut dengan awalan dua garis bawah (misalnya self.__saldo) di Python akan...",
            opsi={
                "A": "Dihapus otomatis saat objek dibuat",
                "B": "Mengalami name mangling sehingga sulit diakses dari luar kelas",
                "C": "Menjadi atribut kelas, bukan atribut objek",
                "D": "Hanya bisa diisi bilangan bulat",
            },
            kunci_jawaban="B",
            topik="Encapsulation",
            tingkat_kesulitan=2,
            id_soal="pbo-mc-2",
        ),
        card_id="card-pbo-5",
    )
    deck_pbo.tambah_soal(
        TrueFalse(
            teks="Fungsi super() dipakai kelas anak untuk memanggil method milik kelas induk.",
            kunci_jawaban=True,
            topik="Inheritance",
            tingkat_kesulitan=1,
            id_soal="pbo-tf-2",
        ),
        card_id="card-pbo-6",
    )

    deck_exc = Deck(
        nama="Exception & Modular Programming",
        deskripsi="Penanganan error, custom exception, dan pemecahan program ke modul.",
        deck_id="deck-pbo-2",
        mata_kuliah=MK_PBO,
    )
    deck_exc.tambah_soal(
        MultipleChoice(
            teks="Blok mana yang selalu dijalankan, baik terjadi exception maupun tidak?",
            opsi={"A": "except", "B": "else", "C": "finally", "D": "raise"},
            kunci_jawaban="C",
            topik="Exception",
            tingkat_kesulitan=1,
            id_soal="exc-mc-1",
        ),
        card_id="card-exc-1",
    )
    deck_exc.tambah_soal(
        TrueFalse(
            teks="Custom exception sebaiknya dibuat dengan mewarisi kelas Exception.",
            kunci_jawaban=True,
            topik="Exception",
            tingkat_kesulitan=1,
            id_soal="exc-tf-1",
        ),
        card_id="card-exc-2",
    )
    deck_exc.tambah_soal(
        MultipleChoice(
            teks="File apa yang menandai sebuah folder sebagai package Python?",
            opsi={
                "A": "main.py",
                "B": "__init__.py",
                "C": "setup.cfg",
                "D": "requirements.txt",
            },
            kunci_jawaban="B",
            topik="Modular Programming",
            tingkat_kesulitan=1,
            id_soal="exc-mc-2",
        ),
        card_id="card-exc-3",
    )
    deck_exc.tambah_soal(
        ShortEssay(
            teks="Mengapa program sebaiknya menangkap exception yang spesifik, bukan semua exception?",
            rubrik=Rubrik(
                jawaban_acuan=(
                    "Menangkap exception spesifik membuat error yang tidak terduga tetap "
                    "terlihat sehingga bug tidak tersembunyi dan penanganannya lebih tepat."
                ),
                kata_kunci=(
                    KataKunci("spesifik", 0.4),
                    KataKunci("tidak tersembunyi", 0.3),
                    KataKunci("bug", 0.3),
                ),
            ),
            topik="Exception",
            tingkat_kesulitan=3,
            id_soal="exc-es-1",
        ),
        card_id="card-exc-4",
    )

    deck_ai = Deck(
        nama="Pengantar Kecerdasan Artifisial",
        deskripsi="Konsep dasar pencarian heuristik, NLP TF-IDF, dan evaluasi model.",
        deck_id="deck-ai",
        mata_kuliah=MK_AI,
    )
    deck_ai.tambah_soal(
        MultipleChoice(
            teks="Metode yang mengukur kemiripan sudut antara dua vektor teks TF-IDF adalah?",
            opsi={
                "A": "Euclidean Distance",
                "B": "Cosine Similarity",
                "C": "Manhattan Distance",
            },
            kunci_jawaban="B",
            topik="NLP Klasik",
            tingkat_kesulitan=1,
            id_soal="ai-mc-1",
        ),
        card_id="card-ai-1",
    )
    deck_ai.tambah_soal(
        TrueFalse(
            teks="Algoritma SuperMemo SM-2 mengizinkan nilai ease factor turun di bawah 1.3.",
            kunci_jawaban=False,
            topik="Spaced Repetition",
            tingkat_kesulitan=2,
            id_soal="ai-tf-1",
        ),
        card_id="card-ai-2",
    )
    deck_ai.tambah_soal(
        ShortEssay(
            teks="Jelaskan cara kerja TF-IDF dalam membobotkan kata pada dokumen.",
            rubrik=Rubrik(
                jawaban_acuan=(
                    "TF menghitung frekuensi kemunculan kata dalam satu dokumen, sedangkan IDF "
                    "menurunkan bobot kata yang terlalu umum muncul di banyak dokumen."
                ),
                kata_kunci=(
                    KataKunci("frekuensi", 0.4),
                    KataKunci("dokumen", 0.3),
                    KataKunci("kata yang terlalu umum", 0.3),
                ),
            ),
            topik="NLP Klasik",
            tingkat_kesulitan=3,
            id_soal="ai-es-1",
        ),
        card_id="card-ai-3",
    )
    deck_ai.tambah_soal(
        MultipleChoice(
            teks="Algoritma pencarian yang memakai fungsi f(n) = g(n) + h(n) adalah?",
            opsi={"A": "BFS", "B": "DFS", "C": "A*", "D": "Hill Climbing"},
            kunci_jawaban="C",
            topik="Pencarian Heuristik",
            tingkat_kesulitan=2,
            id_soal="ai-mc-2",
        ),
        card_id="card-ai-4",
    )
    deck_ai.tambah_soal(
        TrueFalse(
            teks="Akurasi selalu menjadi metrik terbaik untuk dataset yang kelasnya tidak seimbang.",
            kunci_jawaban=False,
            topik="Evaluasi Model",
            tingkat_kesulitan=2,
            id_soal="ai-tf-2",
        ),
        card_id="card-ai-5",
    )

    deck_sda = Deck(
        nama="Struktur Data Dasar",
        deskripsi="Stack, queue, linked list, tree, dan kompleksitas waktu.",
        deck_id="deck-sda",
        mata_kuliah=MK_SDA,
    )
    deck_sda.tambah_soal(
        MultipleChoice(
            teks="Struktur data yang menerapkan prinsip LIFO (Last In First Out) adalah?",
            opsi={"A": "Queue", "B": "Stack", "C": "Array", "D": "Graph"},
            kunci_jawaban="B",
            topik="Stack",
            tingkat_kesulitan=1,
            id_soal="sda-mc-1",
        ),
        card_id="card-sda-1",
    )
    deck_sda.tambah_soal(
        TrueFalse(
            teks="Pencarian biner (binary search) dapat dipakai pada data yang belum terurut.",
            kunci_jawaban=False,
            topik="Searching",
            tingkat_kesulitan=1,
            id_soal="sda-tf-1",
        ),
        card_id="card-sda-2",
    )
    deck_sda.tambah_soal(
        MultipleChoice(
            teks="Kompleksitas waktu binary search pada n data terurut adalah?",
            opsi={"A": "O(1)", "B": "O(n)", "C": "O(log n)", "D": "O(n²)"},
            kunci_jawaban="C",
            topik="Kompleksitas",
            tingkat_kesulitan=2,
            id_soal="sda-mc-2",
        ),
        card_id="card-sda-3",
    )
    deck_sda.tambah_soal(
        ShortEssay(
            teks="Jelaskan perbedaan stack dan queue.",
            rubrik=Rubrik(
                jawaban_acuan=(
                    "Stack mengeluarkan elemen terakhir yang masuk (LIFO), sedangkan queue "
                    "mengeluarkan elemen pertama yang masuk (FIFO)."
                ),
                kata_kunci=(
                    KataKunci("lifo", 0.35),
                    KataKunci("fifo", 0.35),
                    KataKunci("pertama", 0.15),
                    KataKunci("terakhir", 0.15),
                ),
            ),
            topik="Stack & Queue",
            tingkat_kesulitan=2,
            id_soal="sda-es-1",
        ),
        card_id="card-sda-4",
    )
    deck_sda.tambah_soal(
        TrueFalse(
            teks="Pada binary search tree, semua nilai di subtree kiri lebih kecil dari akarnya.",
            kunci_jawaban=True,
            topik="Tree",
            tingkat_kesulitan=2,
            id_soal="sda-tf-2",
        ),
        card_id="card-sda-5",
    )

    return [deck_pbo, deck_exc, deck_ai, deck_sda]


def isi_data_awal_jika_kosong(repository: Repository) -> list[Deck]:
    existing = repository.muat_semua_deck()
    if existing:
        return existing

    daftar_deck = buat_deck_contoh()
    if repository.user_id is not None:
        # tiap akun mendapat salinan dengan ID baru agar tidak bentrok antar pengguna
        daftar_deck = [deck.salin_dengan_id_baru() for deck in daftar_deck]
    for deck in daftar_deck:
        repository.simpan_deck(deck)
    return daftar_deck

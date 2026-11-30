"""Data contoh (seed) bank soal kuliah untuk inisialisasi awal database lokal."""

from __future__ import annotations

from models import Deck, KataKunci, MultipleChoice, Rubrik, ShortEssay, TrueFalse
from storage.repository import Repository


def buat_deck_contoh() -> list[Deck]:
    """Menghasilkan dua Deck berisi soal Pilihan Ganda, Benar/Salah, dan Esai Singkat."""
    deck_pbo = Deck(
        nama="Pemrograman Berorientasi Objek",
        deskripsi="Materi inti OOP Python: 4 pilar, dataclass, relasi kelas, dan exception.",
        deck_id="deck-pbo",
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
            teks="Apa manfaat polimorfisme dalam penerapan Strategy Pattern?",
            rubrik=Rubrik(
                jawaban_acuan=(
                    "Polimorfisme memungkinkan beberapa kelas strategi memiliki method sama "
                    "dengan perilaku berbeda sehingga algoritma dapat ditukar tanpa mengubah kode utama."
                ),
                kata_kunci=(
                    KataKunci("method sama", 0.35),
                    KataKunci("perilaku berbeda", 0.35),
                    KataKunci("algoritma", 0.3),
                ),
            ),
            topik="Polymorphism",
            tingkat_kesulitan=3,
            id_soal="pbo-es-2",
        ),
        card_id="card-pbo-4",
    )

    deck_ai = Deck(
        nama="Pengantar Kecerdasan Artifisial",
        deskripsi="Konsep dasar pencarian heuristik, NLP TF-IDF, dan evaluasi model.",
        deck_id="deck-ai",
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

    return [deck_pbo, deck_ai]


def isi_data_awal_jika_kosong(repository: Repository) -> list[Deck]:
    """Mengisi database dengan data contoh hanya jika belum ada Deck tersimpan."""
    existing = repository.muat_semua_deck()
    if existing:
        return existing

    daftar_deck = buat_deck_contoh()
    for deck in daftar_deck:
        repository.simpan_deck(deck)
    return daftar_deck
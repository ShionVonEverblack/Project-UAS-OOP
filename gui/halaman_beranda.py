from __future__ import annotations

from collections.abc import Callable
from datetime import date

import customtkinter as ctk

from gui import tema
from gui.halaman_mata_kuliah import OpsiLatihan
from models import Deck, Pengguna
from services import AnalyticsService
from storage import Repository

NAMA_HARI = ("Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu")
NAMA_BULAN = (
    "Januari", "Februari", "Maret", "April", "Mei", "Juni",
    "Juli", "Agustus", "September", "Oktober", "November", "Desember",
)


def tanggal_indonesia(tgl: date) -> str:
    return f"{NAMA_HARI[tgl.weekday()]}, {tgl.day} {NAMA_BULAN[tgl.month - 1]} {tgl.year}"


class HalamanBeranda(ctk.CTkFrame):
    KOLOM_GRID = 3

    def __init__(
        self,
        parent: ctk.CTkFrame,
        repository: Repository,
        pengguna: Pengguna,
        on_buka_mata_kuliah: Callable[[str], None],
        on_mulai_latihan: Callable[[str, OpsiLatihan], None],
        on_tambah_materi: Callable[[], None],
    ) -> None:
        super().__init__(parent, fg_color="transparent")
        self.__repo = repository
        self.__pengguna = pengguna
        self.__on_buka = on_buka_mata_kuliah
        self.__on_mulai = on_mulai_latihan
        self.__on_tambah = on_tambah_materi

        daftar_deck = self.__repo.muat_semua_deck()
        ringkasan = AnalyticsService(self.__repo).ringkasan_performa()
        self._bangun(daftar_deck, ringkasan)

    def _bangun(self, daftar_deck: list[Deck], ringkasan: dict[str, object]) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)
        total_due = int(ringkasan["total_jatuh_tempo"])

        sub = tanggal_indonesia(date.today())
        sub += f"  ·  {total_due} kartu menunggu diulang hari ini" if total_due else "  ·  Semua kartu sudah terjadwal"
        tema.kepala_halaman(self, f"Halo, {self.__pengguna.nama_panggilan}!", sub).grid(
            row=0, column=0, sticky="w", pady=(0, 16)
        )

        # ringkasan angka
        baris_kpi = ctk.CTkFrame(self, fg_color="transparent")
        baris_kpi.grid(row=1, column=0, sticky="ew", pady=(0, 14))
        kpi = (
            ("flame", "Jatuh tempo hari ini", str(total_due), tema.MERAH, tema.MERAH_MUDA),
            ("cards", "Total soal", str(ringkasan["total_kartu"]), tema.BIRU, tema.NAVY_MUDA),
            ("target", "Akurasi", f"{ringkasan['akurasi_global']}%", tema.HIJAU, tema.HIJAU_MUDA),
            ("check", "Jawaban terkumpul", str(ringkasan["total_review"]), "#B7791F", tema.EMAS_MUDA),
        )
        for indeks, (nama_ikon, judul, nilai, warna, latar) in enumerate(kpi):
            baris_kpi.columnconfigure(indeks, weight=1, uniform="kpi")
            kartu = tema.kartu(baris_kpi)
            kartu.grid(row=0, column=indeks, sticky="ew", padx=(0 if indeks == 0 else 6, 0 if indeks == 3 else 6))
            ctk.CTkLabel(
                kartu, text="", image=tema.ikon(nama_ikon, warna, 22),
                fg_color=latar, corner_radius=10, width=44, height=44,
            ).pack(side="left", padx=(14, 12), pady=14)
            teks = ctk.CTkFrame(kartu, fg_color="transparent")
            teks.pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(teks, text=nilai, font=tema.font(22, True), text_color=tema.TEKS, anchor="w").pack(anchor="w")
            ctk.CTkLabel(teks, text=judul, font=tema.font(12), text_color=tema.REDUP, anchor="w").pack(anchor="w")

        self._bangun_ajakan(daftar_deck, total_due).grid(row=2, column=0, sticky="ew", pady=(0, 18))

        # grid mata kuliah
        area = ctk.CTkFrame(self, fg_color="transparent")
        area.grid(row=3, column=0, sticky="nsew")
        area.columnconfigure(0, weight=1)
        area.rowconfigure(1, weight=1)
        judul = ctk.CTkFrame(area, fg_color="transparent")
        judul.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        ctk.CTkLabel(
            judul, text="Mata Kuliah Kamu", font=tema.font(17, True), text_color=tema.TEKS
        ).pack(side="left")
        ctk.CTkLabel(
            judul, text="Pilih mata kuliah untuk mulai berlatih", font=tema.font(12), text_color=tema.REDUP
        ).pack(side="left", padx=(10, 0), pady=(3, 0))

        gulir = ctk.CTkScrollableFrame(area, fg_color="transparent", corner_radius=0)
        gulir.grid(row=1, column=0, sticky="nsew")
        for kolom in range(self.KOLOM_GRID):
            gulir.columnconfigure(kolom, weight=1, uniform="mk")

        per_mk: dict[str, list[Deck]] = {}
        for deck in daftar_deck:
            per_mk.setdefault(deck.mata_kuliah, []).append(deck)

        posisi = 0
        for mata_kuliah, decks in per_mk.items():
            self._kartu_mata_kuliah(gulir, mata_kuliah, decks).grid(
                row=posisi // self.KOLOM_GRID, column=posisi % self.KOLOM_GRID,
                sticky="nsew", padx=6, pady=6,
            )
            posisi += 1
        self._kartu_tambah(gulir).grid(
            row=posisi // self.KOLOM_GRID, column=posisi % self.KOLOM_GRID,
            sticky="nsew", padx=6, pady=6,
        )

    def _bangun_ajakan(self, daftar_deck: list[Deck], total_due: int) -> ctk.CTkFrame:
        banner = ctk.CTkFrame(self, fg_color=tema.NAVY, corner_radius=14)
        teks = ctk.CTkFrame(banner, fg_color="transparent")
        teks.pack(side="left", padx=22, pady=16, fill="x", expand=True)

        deck_prioritas = max(
            daftar_deck, key=lambda d: sum(1 for k in d if k.is_jatuh_tempo()), default=None
        )
        due_prioritas = sum(1 for k in deck_prioritas if k.is_jatuh_tempo()) if deck_prioritas else 0

        if deck_prioritas is not None and due_prioritas:
            judul = f"Waktunya mengulang: {deck_prioritas.nama}"
            ket = f"{due_prioritas} kartu di deck ini sudah jatuh tempo. Ulangi sekarang sebelum lupa."
            label_tombol = "Mulai Ulangan"
            opsi = OpsiLatihan(mode=OpsiLatihan.MODE_TERJADWAL)
        elif deck_prioritas is not None:
            judul = "Tidak ada kartu yang jatuh tempo"
            ket = f"Mau latihan acak dari {deck_prioritas.nama} sambil menunggu jadwal berikutnya?"
            label_tombol = "Latihan Acak"
            opsi = OpsiLatihan(mode=OpsiLatihan.MODE_ACAK)
        else:
            judul = "Belum ada materi"
            ket = "Buat deck soal pertama untuk mulai belajar."
            label_tombol = "Tambah Materi"
            opsi = None

        ctk.CTkLabel(teks, text=judul, font=tema.font(17, True), text_color="#FFFFFF", anchor="w").pack(anchor="w")
        ctk.CTkLabel(teks, text=ket, font=tema.font(13), text_color="#C9D4E5", anchor="w").pack(anchor="w", pady=(2, 0))

        if opsi is not None and deck_prioritas is not None:
            perintah = lambda: self.__on_mulai(deck_prioritas.deck_id, opsi)  # noqa: E731
            nama_ikon = "player-play"
        else:
            perintah = self.__on_tambah
            nama_ikon = "plus"
        tema.tombol(
            banner, label_tombol, perintah, "aksen", nama_ikon=nama_ikon, height=42, width=170
        ).pack(side="right", padx=22)
        return banner

    def _kartu_mata_kuliah(self, parent: ctk.CTkFrame, mata_kuliah: str, decks: list[Deck]) -> ctk.CTkFrame:
        nama_ikon, warna, lembut = tema.gaya_mata_kuliah(mata_kuliah)
        semua_kartu = [k for d in decks for k in d]
        total = len(semua_kartu)
        due = sum(1 for k in semua_kartu if k.is_jatuh_tempo())
        dipelajari = sum(1 for k in semua_kartu if k.total_reviews > 0)

        kartu = tema.kartu(parent, height=190)
        kartu.grid_propagate(False)
        kartu.columnconfigure(0, weight=1)

        atas = ctk.CTkFrame(kartu, fg_color="transparent")
        atas.grid(row=0, column=0, sticky="ew", padx=18, pady=(18, 0))
        ctk.CTkLabel(
            atas, text="", image=tema.ikon(nama_ikon, "#FFFFFF", 26),
            fg_color=warna, corner_radius=12, width=52, height=52,
        ).pack(side="left")
        if not total:
            tema.lencana(atas, "Belum ada soal", tema.REDUP, "#E2E8F0").pack(side="right", anchor="n")
        elif due:
            tema.lencana(atas, f"{due} jatuh tempo", tema.MERAH, tema.MERAH_MUDA).pack(side="right", anchor="n")
        else:
            tema.lencana(atas, "Terjadwal", tema.HIJAU, tema.HIJAU_MUDA, "check").pack(side="right", anchor="n")

        ctk.CTkLabel(
            kartu, text=mata_kuliah, font=tema.font(16, True), text_color=tema.TEKS,
            anchor="w", justify="left", wraplength=260,
        ).grid(row=1, column=0, sticky="w", padx=18, pady=(12, 0))
        ctk.CTkLabel(
            kartu, text=f"{len(decks)} deck  ·  {total} soal", font=tema.font(12),
            text_color=tema.REDUP, anchor="w",
        ).grid(row=2, column=0, sticky="w", padx=18)

        bawah = ctk.CTkFrame(kartu, fg_color="transparent")
        bawah.grid(row=3, column=0, sticky="ew", padx=18, pady=(10, 16))
        bawah.columnconfigure(0, weight=1)
        bar = ctk.CTkProgressBar(bawah, height=8, progress_color=warna, fg_color=lembut)
        bar.set(dipelajari / total if total else 0)
        bar.grid(row=0, column=0, sticky="ew")
        ctk.CTkLabel(
            bawah, text=f"{dipelajari}/{total} dipelajari", font=tema.font(11),
            text_color=tema.REDUP,
        ).grid(row=0, column=1, padx=(10, 0))
        kartu.rowconfigure(3, weight=1)

        tema.jadikan_klik(kartu, lambda: self.__on_buka(mata_kuliah), kartu_hover=kartu)
        return kartu

    def _kartu_tambah(self, parent: ctk.CTkFrame) -> ctk.CTkFrame:
        kartu = ctk.CTkFrame(
            parent, fg_color="transparent", corner_radius=12, border_width=2,
            border_color="#CBD5E1", height=190,
        )
        kartu.grid_propagate(False)
        isi = ctk.CTkFrame(kartu, fg_color="transparent")
        isi.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(
            isi, text="", image=tema.ikon("plus", tema.REDUP, 26),
            fg_color="#E2E8F0", corner_radius=24, width=48, height=48,
        ).pack()
        ctk.CTkLabel(isi, text="Tambah mata kuliah", font=tema.font(14, True), text_color=tema.REDUP).pack(pady=(8, 0))
        ctk.CTkLabel(isi, text="Buat deck soal baru", font=tema.font(12), text_color=tema.REDUP).pack()
        tema.jadikan_klik(kartu, self.__on_tambah)
        return kartu

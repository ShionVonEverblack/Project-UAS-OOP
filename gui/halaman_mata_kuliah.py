from __future__ import annotations

from collections.abc import Callable
from datetime import date

import customtkinter as ctk

from gui import tema
from gui.opsi_latihan import OpsiLatihan
from models import Deck
from storage import Repository

__all__ = ["HalamanMataKuliah", "OpsiLatihan"]


class HalamanMataKuliah(ctk.CTkFrame):
    PENJELASAN_MODE = {
        OpsiLatihan.MODE_TERJADWAL: "Hanya kartu yang jatuh tempo hari ini, dijadwalkan ulang dengan SM-2.",
        OpsiLatihan.MODE_ACAK: "Semua soal di deck dengan urutan acak. Cocok untuk latihan bebas.",
        OpsiLatihan.MODE_UJIAN: "Semua soal diacak dan diulang padat sampai tanggal ujian (Cram Mode).",
    }

    def __init__(
        self,
        parent: ctk.CTkFrame,
        repository: Repository,
        mata_kuliah: str,
        on_kembali: Callable[[], None],
        on_mulai: Callable[[str, OpsiLatihan], None],
    ) -> None:
        super().__init__(parent, fg_color="transparent")
        self.__repo = repository
        self.__mata_kuliah = mata_kuliah
        self.__on_mulai = on_mulai
        self.__decks: list[Deck] = [
            d for d in self.__repo.muat_semua_deck() if d.mata_kuliah == mata_kuliah
        ]
        self.__tombol_mulai: dict[str, ctk.CTkButton] = {}

        self.columnconfigure(0, weight=1)
        self.rowconfigure(3, weight=1)

        tema.tombol(
            self, "Kembali ke Beranda", on_kembali, "teks", nama_ikon="arrow-left",
            width=170, anchor="w",
        ).grid(row=0, column=0, sticky="w", pady=(0, 8))
        self._bangun_kepala().grid(row=1, column=0, sticky="ew", pady=(0, 16))
        self._bangun_pengaturan().grid(row=2, column=0, sticky="ew", pady=(0, 14))

        gulir = ctk.CTkScrollableFrame(self, fg_color="transparent", corner_radius=0)
        gulir.grid(row=3, column=0, sticky="nsew")
        gulir.columnconfigure(0, weight=1)
        for indeks, deck in enumerate(self.__decks):
            self._kartu_deck(gulir, deck).grid(row=indeks, column=0, sticky="ew", pady=5, padx=(0, 6))
        self._perbarui_tombol()

    def _bangun_kepala(self) -> ctk.CTkFrame:
        nama_ikon, warna, _ = tema.gaya_mata_kuliah(self.__mata_kuliah)
        kepala = ctk.CTkFrame(self, fg_color="transparent")
        ctk.CTkLabel(
            kepala, text="", image=tema.ikon(nama_ikon, "#FFFFFF", 30),
            fg_color=warna, corner_radius=14, width=60, height=60,
        ).pack(side="left")
        total_soal = sum(len(d) for d in self.__decks)
        tema.kepala_halaman(
            kepala, self.__mata_kuliah, f"{len(self.__decks)} deck  ·  {total_soal} soal"
        ).pack(side="left", padx=(16, 0))
        return kepala

    def _bangun_pengaturan(self) -> ctk.CTkFrame:
        kartu = tema.kartu(self)
        kartu.columnconfigure(1, weight=1)
        tema.judul_kartu(kartu, "Cara berlatih").grid(
            row=0, column=0, columnspan=3, sticky="w", padx=18, pady=(14, 8)
        )

        tema.label(kartu, "Mode", font=tema.font(13, True)).grid(row=1, column=0, sticky="w", padx=(18, 12))
        self.__pilih_mode = tema.PilihanSegmen(kartu, OpsiLatihan.SEMUA_MODE, command=self._saat_ganti_mode)
        self.__pilih_mode.grid(row=1, column=1, sticky="w", pady=4)

        self.__wadah_tanggal = ctk.CTkFrame(kartu, fg_color="transparent")
        self.__wadah_tanggal.grid(row=1, column=2, sticky="e", padx=(12, 18))
        tema.label(self.__wadah_tanggal, "Tgl ujian").pack(side="left", padx=(0, 6))
        self.__entry_tanggal = tema.isian(self.__wadah_tanggal, width=110, placeholder_text="YYYY-MM-DD")
        self.__entry_tanggal.insert(0, OpsiLatihan().tanggal_ujian.isoformat())
        self.__entry_tanggal.pack(side="left")

        self.__lbl_penjelasan = tema.label(kartu, "", True, font=tema.font(12))
        self.__lbl_penjelasan.grid(row=2, column=1, columnspan=2, sticky="w", pady=(0, 8))

        tema.label(kartu, "Waktu per soal", font=tema.font(13, True)).grid(row=3, column=0, sticky="w", padx=(18, 12))
        self.__pilih_waktu = tema.PilihanSegmen(kartu, tuple(OpsiLatihan.PILIHAN_WAKTU))
        self.__pilih_waktu.set("60 dtk")
        self.__pilih_waktu.grid(row=3, column=1, sticky="w", pady=4)

        tema.label(kartu, "Penilai esai", font=tema.font(13, True)).grid(row=4, column=0, sticky="w", padx=(18, 12))
        self.__combo_penilai = tema.pilihan(kartu, OpsiLatihan.SEMUA_PENILAI, width=260)
        self.__combo_penilai.set(OpsiLatihan.PENILAI_GABUNGAN)
        self.__combo_penilai.grid(row=4, column=1, sticky="w", pady=(4, 16))

        self._saat_ganti_mode(OpsiLatihan.MODE_TERJADWAL)
        return kartu

    def _saat_ganti_mode(self, mode: str) -> None:
        self.__lbl_penjelasan.configure(text=self.PENJELASAN_MODE[mode], text_color=tema.REDUP)
        if mode == OpsiLatihan.MODE_UJIAN:
            self.__wadah_tanggal.grid()
        else:
            self.__wadah_tanggal.grid_remove()
        self._perbarui_tombol()

    def _opsi_dasar(self) -> OpsiLatihan:
        return OpsiLatihan(mode=self.__pilih_mode.get())

    def _kartu_deck(self, parent: ctk.CTkFrame, deck: Deck) -> ctk.CTkFrame:
        _, warna, lembut = tema.gaya_mata_kuliah(self.__mata_kuliah)
        kartu = tema.kartu(parent)
        kartu.columnconfigure(1, weight=1)
        ctk.CTkLabel(
            kartu, text="", image=tema.ikon("cards", warna, 24),
            fg_color=lembut, corner_radius=12, width=50, height=50,
        ).grid(row=0, column=0, rowspan=3, padx=(18, 14), pady=16)

        ctk.CTkLabel(
            kartu, text=deck.nama, font=tema.font(15, True), text_color=tema.TEKS, anchor="w"
        ).grid(row=0, column=1, sticky="sw", pady=(14, 0))
        if deck.deskripsi:
            ctk.CTkLabel(
                kartu, text=deck.deskripsi, font=tema.font(12), text_color=tema.REDUP,
                anchor="w", justify="left", wraplength=520,
            ).grid(row=1, column=1, sticky="w")

        info = ctk.CTkFrame(kartu, fg_color="transparent")
        info.grid(row=2, column=1, sticky="w", pady=(6, 14))
        due = sum(1 for k in deck if k.is_jatuh_tempo())
        dipelajari = sum(1 for k in deck if k.total_reviews > 0)
        tema.lencana(info, f"{len(deck)} soal", tema.NAVY, tema.NAVY_MUDA, "cards").pack(side="left")
        if due:
            tema.lencana(info, f"{due} jatuh tempo", tema.MERAH, tema.MERAH_MUDA, "flame").pack(side="left", padx=6)
        tema.lencana(info, f"{dipelajari} dipelajari", tema.HIJAU, tema.HIJAU_MUDA, "check").pack(side="left", padx=(0 if due else 6, 0))

        btn = tema.tombol(
            kartu, "Mulai", lambda d=deck: self._mulai(d), "aksen",
            nama_ikon="player-play", width=150, height=42,
        )
        btn.grid(row=0, column=2, rowspan=3, padx=18)
        self.__tombol_mulai[deck.deck_id] = btn
        return kartu

    def _perbarui_tombol(self) -> None:
        opsi = self._opsi_dasar()
        for deck in self.__decks:
            btn = self.__tombol_mulai.get(deck.deck_id)
            if btn is None:
                continue
            jumlah = opsi.jumlah_soal(deck)
            if jumlah:
                btn.configure(state="normal", text=f" Mulai ({jumlah})")
            elif len(deck) == 0:
                btn.configure(state="disabled", text=" Belum ada soal")
            else:
                btn.configure(state="disabled", text=" Belum jatuh tempo")

    def _mulai(self, deck: Deck) -> None:
        tanggal = OpsiLatihan().tanggal_ujian
        if self.__pilih_mode.get() == OpsiLatihan.MODE_UJIAN:
            try:
                tanggal = date.fromisoformat(self.__entry_tanggal.get().strip())
            except ValueError:
                self.__lbl_penjelasan.configure(
                    text="Format tanggal ujian harus YYYY-MM-DD, contoh 2026-12-20.",
                    text_color=tema.MERAH,
                )
                return
        opsi = OpsiLatihan(
            mode=self.__pilih_mode.get(),
            batas_waktu_detik=OpsiLatihan.PILIHAN_WAKTU[self.__pilih_waktu.get()],
            penilai=self.__combo_penilai.get(),
            tanggal_ujian=tanggal,
        )
        self.__on_mulai(deck.deck_id, opsi)

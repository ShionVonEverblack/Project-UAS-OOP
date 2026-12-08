from __future__ import annotations

from collections.abc import Callable

import customtkinter as ctk

from gui import tema
from models import Pengguna
from services import AuthService
from utils.exceptions import BagBugBagError


class HalamanMasuk(ctk.CTkFrame):
    """Halaman masuk dan daftar akun. Tiap mahasiswa punya data belajar sendiri."""

    FITUR = (
        ("calendar-event", "Jadwal ulang otomatis", "Kartu muncul lagi tepat saat mulai lupa (SM-2)."),
        ("pencil", "Esai dinilai instan", "Rubrik kata kunci + TF-IDF memberi umpan balik konsep."),
        ("chart-bar", "Pantau perkembangan", "Akurasi, skor, dan kartu tersulit per mata kuliah."),
    )

    def __init__(
        self,
        parent: ctk.CTk,
        auth: AuthService,
        on_berhasil: Callable[[Pengguna], None],
    ) -> None:
        super().__init__(parent, fg_color=tema.LATAR, corner_radius=0)
        self.__auth = auth
        self.__on_berhasil = on_berhasil
        self.__mode = "Masuk"
        self.__isian: dict[str, ctk.CTkEntry] = {}

        self.columnconfigure(0, weight=5, uniform="kolom")
        self.columnconfigure(1, weight=6, uniform="kolom")
        self.rowconfigure(0, weight=1)
        self._bangun_panel_kiri()
        self._bangun_panel_form()
        self._render_form()

    def _bangun_panel_kiri(self) -> None:
        panel = ctk.CTkFrame(self, fg_color=tema.NAVY, corner_radius=0)
        panel.grid(row=0, column=0, sticky="nsew")
        isi = ctk.CTkFrame(panel, fg_color="transparent")
        isi.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.78)

        ctk.CTkLabel(
            isi,
            text="",
            image=tema.ikon("cards", tema.NAVY, 34),
            fg_color=tema.EMAS,
            corner_radius=16,
            width=64,
            height=64,
        ).pack(anchor="w")
        ctk.CTkLabel(
            isi, text="BagBugBag", font=tema.font(34, True), text_color="#FFFFFF"
        ).pack(anchor="w", pady=(18, 4))
        ctk.CTkLabel(
            isi,
            text="Latihan soal yang menyesuaikan diri dengan ingatanmu.",
            font=tema.font(15),
            text_color=tema.EMAS,
            wraplength=360,
            justify="left",
        ).pack(anchor="w", pady=(0, 30))

        for nama_ikon, judul, keterangan in self.FITUR:
            baris = ctk.CTkFrame(isi, fg_color="transparent")
            baris.pack(fill="x", pady=8)
            ctk.CTkLabel(
                baris,
                text="",
                image=tema.ikon(nama_ikon, tema.EMAS, 20),
                fg_color=tema.NAVY_HOVER,
                corner_radius=10,
                width=40,
                height=40,
            ).pack(side="left", anchor="n")
            teks = ctk.CTkFrame(baris, fg_color="transparent")
            teks.pack(side="left", padx=(12, 0), fill="x", expand=True)
            ctk.CTkLabel(
                teks, text=judul, font=tema.font(14, True), text_color="#FFFFFF", anchor="w"
            ).pack(anchor="w")
            ctk.CTkLabel(
                teks,
                text=keterangan,
                font=tema.font(12),
                text_color="#9FB0C8",
                anchor="w",
                wraplength=300,
                justify="left",
            ).pack(anchor="w")

    def _bangun_panel_form(self) -> None:
        kanan = ctk.CTkFrame(self, fg_color=tema.LATAR, corner_radius=0)
        kanan.grid(row=0, column=1, sticky="nsew")
        self.__kartu_form = tema.kartu(kanan, width=420)
        self.__kartu_form.place(relx=0.5, rely=0.5, anchor="center")

        self.__lbl_judul = ctk.CTkLabel(
            self.__kartu_form, text="", font=tema.font(24, True), text_color=tema.TEKS
        )
        self.__lbl_judul.pack(anchor="w", padx=36, pady=(32, 2))
        self.__lbl_sub = ctk.CTkLabel(
            self.__kartu_form, text="", font=tema.font(13), text_color=tema.REDUP
        )
        self.__lbl_sub.pack(anchor="w", padx=36)

        self.__pilih_mode = tema.PilihanSegmen(
            self.__kartu_form, ["Masuk", "Daftar"], command=self._ganti_mode, tinggi=40
        )
        self.__pilih_mode.set("Masuk")
        self.__pilih_mode.pack(fill="x", padx=36, pady=(20, 6))

        self.__wadah_isian = ctk.CTkFrame(self.__kartu_form, fg_color="transparent")
        self.__wadah_isian.pack(fill="x", padx=36)

        self.__lbl_error = ctk.CTkLabel(
            self.__kartu_form,
            text="",
            font=tema.font(12),
            text_color=tema.MERAH,
            wraplength=340,
            justify="left",
            anchor="w",
        )
        self.__lbl_error.pack(fill="x", padx=36, pady=(6, 0))

        self.__btn_kirim = tema.tombol(
            self.__kartu_form, "Masuk", self._kirim, "aksen", height=44, width=348
        )
        self.__btn_kirim.pack(padx=36, pady=(8, 34))

    def _ganti_mode(self, mode: str) -> None:
        self.__mode = mode
        self._render_form()

    def _render_form(self) -> None:
        for widget in self.__wadah_isian.winfo_children():
            widget.destroy()
        self.__isian.clear()
        self.__lbl_error.configure(text="")

        if self.__mode == "Masuk":
            self.__lbl_judul.configure(text="Selamat datang kembali")
            self.__lbl_sub.configure(text="Masuk untuk melanjutkan latihanmu.")
            daftar = [("username", "Username", False), ("password", "Password", True)]
            self.__btn_kirim.configure(text="Masuk")
        else:
            self.__lbl_judul.configure(text="Buat akun baru")
            self.__lbl_sub.configure(text="Akun baru langsung berisi contoh soal.")
            daftar = [
                ("nama", "Nama lengkap", False),
                ("username", "Username", False),
                ("password", "Password (min. 6 karakter)", True),
                ("konfirmasi", "Ulangi password", True),
            ]
            self.__btn_kirim.configure(text="Daftar & Masuk")

        for kunci, judul, rahasia in daftar:
            ctk.CTkLabel(
                self.__wadah_isian,
                text=judul,
                font=tema.font(12, True),
                text_color=tema.TEKS,
                anchor="w",
            ).pack(anchor="w", pady=(10, 4))
            baris = ctk.CTkFrame(self.__wadah_isian, fg_color="transparent")
            baris.pack(fill="x")
            entry = tema.isian(baris, height=40, show="•" if rahasia else "")
            entry.pack(side="left", fill="x", expand=True)
            entry.bind("<Return>", lambda _e: self._kirim())
            if rahasia:
                self._tombol_lihat(baris, entry)
            self.__isian[kunci] = entry

        pertama = next(iter(self.__isian.values()))
        self.after(50, lambda: pertama.winfo_exists() and pertama.focus_set())

    @staticmethod
    def _tombol_lihat(parent: ctk.CTkFrame, entry: ctk.CTkEntry) -> None:
        def alih() -> None:
            tersembunyi = entry.cget("show") == "•"
            entry.configure(show="" if tersembunyi else "•")
            btn.configure(image=tema.ikon("eye-off" if tersembunyi else "eye", tema.REDUP, 18))

        btn = ctk.CTkButton(
            parent,
            text="",
            image=tema.ikon("eye", tema.REDUP, 18),
            width=40,
            height=40,
            fg_color="#E2E8F0",
            hover_color="#CBD5E1",
            corner_radius=8,
            command=alih,
        )
        btn.pack(side="left", padx=(6, 0))

    def _kirim(self) -> None:
        nilai = {kunci: entry.get() for kunci, entry in self.__isian.items()}
        try:
            if self.__mode == "Daftar":
                self.__auth.daftar(
                    nilai["username"], nilai["nama"], nilai["password"], nilai["konfirmasi"]
                )
            pengguna = self.__auth.masuk(nilai["username"], nilai["password"])
        except BagBugBagError as err:
            self.__lbl_error.configure(text=str(err))
            return
        self.__on_berhasil(pengguna)

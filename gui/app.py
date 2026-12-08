from __future__ import annotations

from collections.abc import Callable
from datetime import date

import customtkinter as ctk

from gui import tema
from gui.halaman_beranda import HalamanBeranda
from gui.halaman_masuk import HalamanMasuk
from gui.halaman_mata_kuliah import HalamanMataKuliah, OpsiLatihan
from gui.tab_deck import TabDeck
from gui.tab_stats import TabStats
from gui.tab_study import TabStudy
from models import Pengguna
from services import AuthService
from storage import Repository


class BagBugBagApp(ctk.CTk):
    def __init__(self, db_path: str = "data/bagbugbag.db") -> None:
        super().__init__()
        tema.terapkan_tema(self)
        self.title("BagBugBag — Aplikasi Belajar Adaptif")
        self.geometry("1180x760")
        self.minsize(1040, 700)
        self.configure(fg_color=tema.LATAR)

        self.__repo_utama = Repository(db_path)
        self.__auth = AuthService(self.__repo_utama)
        self.__halaman_aktif: ctk.CTkFrame | None = None
        self.tampilkan_halaman_masuk()

    @property
    def auth(self) -> AuthService:
        return self.__auth

    def _ganti_halaman(self, halaman: ctk.CTkFrame) -> None:
        if self.__halaman_aktif is not None:
            self.__halaman_aktif.destroy()
        self.__halaman_aktif = halaman
        halaman.pack(fill="both", expand=True)

    def tampilkan_halaman_masuk(self) -> None:
        self._ganti_halaman(HalamanMasuk(self, self.__auth, on_berhasil=self._saat_masuk))

    def _saat_masuk(self, pengguna: Pengguna) -> None:
        kerangka = KerangkaUtama(
            self,
            pengguna=pengguna,
            repository=self.__auth.repository_pengguna(),
            on_keluar=self._saat_keluar,
        )
        self._ganti_halaman(kerangka)

    def _saat_keluar(self) -> None:
        self.__auth.keluar()
        self.tampilkan_halaman_masuk()


class KerangkaUtama(ctk.CTkFrame):
    """Sidebar navigasi + area konten untuk pengguna yang sudah masuk."""

    MENU = (
        ("beranda", "Beranda", "home"),
        ("kelola", "Kelola Soal", "pencil"),
        ("statistik", "Statistik", "chart-bar"),
    )

    def __init__(
        self,
        parent: ctk.CTk,
        pengguna: Pengguna,
        repository: Repository,
        on_keluar: Callable[[], None],
    ) -> None:
        super().__init__(parent, fg_color=tema.LATAR, corner_radius=0)
        self.__pengguna = pengguna
        self.__repo = repository
        self.__on_keluar = on_keluar
        self.__tombol_menu: dict[str, ctk.CTkButton] = {}
        self.__konten: ctk.CTkFrame | None = None

        self.columnconfigure(1, weight=1)
        self.rowconfigure(0, weight=1)
        self.__sidebar = self._bangun_sidebar()
        self.__area = ctk.CTkFrame(self, fg_color="transparent", corner_radius=0)
        self.__area.grid(row=0, column=1, sticky="nsew")
        self.buka_beranda()

    def _bangun_sidebar(self) -> ctk.CTkFrame:
        sidebar = ctk.CTkFrame(self, fg_color=tema.NAVY, corner_radius=0, width=230)
        sidebar.grid(row=0, column=0, sticky="nsw")
        sidebar.grid_propagate(False)
        sidebar.columnconfigure(0, weight=1)
        sidebar.rowconfigure(5, weight=1)

        logo = ctk.CTkFrame(sidebar, fg_color="transparent")
        logo.grid(row=0, column=0, sticky="ew", padx=20, pady=(24, 28))
        ctk.CTkLabel(
            logo,
            text="",
            image=tema.ikon("cards", tema.NAVY, 22),
            fg_color=tema.EMAS,
            corner_radius=10,
            width=38,
            height=38,
        ).pack(side="left")
        ctk.CTkLabel(
            logo, text="BagBugBag", font=tema.font(19, True), text_color="#FFFFFF"
        ).pack(side="left", padx=(10, 0))

        for baris, (kunci, judul, nama_ikon) in enumerate(self.MENU, start=1):
            btn = ctk.CTkButton(
                sidebar,
                text=f"  {judul}",
                image=tema.ikon(nama_ikon, "#C9D4E5", 20),
                compound="left",
                anchor="w",
                height=44,
                corner_radius=10,
                font=tema.font(14, True),
                fg_color="transparent",
                hover_color=tema.NAVY_HOVER,
                text_color="#C9D4E5",
                command=lambda k=kunci: self._navigasi(k),
            )
            btn.grid(row=baris, column=0, sticky="ew", padx=14, pady=3)
            self.__tombol_menu[kunci] = btn

        profil = ctk.CTkFrame(sidebar, fg_color=tema.NAVY_HOVER, corner_radius=12)
        profil.grid(row=6, column=0, sticky="ew", padx=14, pady=(0, 10))
        inisial = "".join(kata[0] for kata in self.__pengguna.nama_lengkap.split()[:2]).upper()
        ctk.CTkLabel(
            profil,
            text=inisial,
            font=tema.font(14, True),
            text_color=tema.NAVY,
            fg_color=tema.EMAS,
            corner_radius=18,
            width=36,
            height=36,
        ).pack(side="left", padx=(10, 8), pady=10)
        teks_profil = ctk.CTkFrame(profil, fg_color="transparent")
        teks_profil.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(
            teks_profil,
            text=self._potong(self.__pengguna.nama_lengkap, 18),
            font=tema.font(13, True),
            text_color="#FFFFFF",
            anchor="w",
        ).pack(anchor="w")
        ctk.CTkLabel(
            teks_profil,
            text=f"@{self.__pengguna.username}",
            font=tema.font(12),
            text_color="#9FB0C8",
            anchor="w",
        ).pack(anchor="w")

        ctk.CTkButton(
            sidebar,
            text="  Keluar",
            image=tema.ikon("logout", "#C9D4E5", 20),
            compound="left",
            anchor="w",
            height=40,
            corner_radius=10,
            font=tema.font(13, True),
            fg_color="transparent",
            hover_color=tema.NAVY_HOVER,
            text_color="#C9D4E5",
            command=self.__on_keluar,
        ).grid(row=7, column=0, sticky="ew", padx=14, pady=(0, 18))
        return sidebar

    @staticmethod
    def _potong(teks: str, batas: int) -> str:
        return teks if len(teks) <= batas else teks[: batas - 1] + "…"

    def _tandai_menu(self, aktif: str | None) -> None:
        for kunci, btn in self.__tombol_menu.items():
            dipilih = kunci == aktif
            nama_ikon = next(m[2] for m in self.MENU if m[0] == kunci)
            warna = tema.NAVY if dipilih else "#C9D4E5"
            btn.configure(
                fg_color=tema.EMAS if dipilih else "transparent",
                hover_color="#D4B054" if dipilih else tema.NAVY_HOVER,
                text_color=warna,
                image=tema.ikon(nama_ikon, warna, 20),
            )

    def _pasang_konten(self, halaman: ctk.CTkFrame, menu: str | None, padding: bool = True) -> None:
        if self.__konten is not None:
            self.__konten.destroy()
        self.__konten = halaman
        jarak = (28, 22) if padding else (0, 0)
        halaman.pack(fill="both", expand=True, padx=jarak[0], pady=jarak[1])
        self._tandai_menu(menu)

    def _navigasi(self, kunci: str) -> None:
        {"beranda": self.buka_beranda, "kelola": self.buka_kelola, "statistik": self.buka_statistik}[
            kunci
        ]()

    def _tampilkan_sidebar(self, tampil: bool) -> None:
        if tampil:
            self.__sidebar.grid()
        else:
            self.__sidebar.grid_remove()

    def buka_beranda(self) -> None:
        self._tampilkan_sidebar(True)
        self._pasang_konten(
            HalamanBeranda(
                self.__area,
                self.__repo,
                self.__pengguna,
                on_buka_mata_kuliah=self.buka_mata_kuliah,
                on_mulai_latihan=self.mulai_latihan,
                on_tambah_materi=lambda: self.buka_kelola(buka_dialog=True),
            ),
            "beranda",
        )

    def buka_mata_kuliah(self, mata_kuliah: str) -> None:
        self._tampilkan_sidebar(True)
        self._pasang_konten(
            HalamanMataKuliah(
                self.__area,
                self.__repo,
                mata_kuliah,
                on_kembali=self.buka_beranda,
                on_mulai=self.mulai_latihan,
            ),
            "beranda",
        )

    def mulai_latihan(self, deck_id: str, opsi: OpsiLatihan) -> None:
        deck = self.__repo.muat_deck(deck_id)
        if deck is None:
            return
        kuis = TabStudy(
            self.__area,
            self.__repo,
            on_data_changed=lambda: None,
            on_selesai=lambda: self.buka_mata_kuliah(deck.mata_kuliah),
        )
        # mode fokus: sidebar disembunyikan selama kuis
        self._tampilkan_sidebar(False)
        self._pasang_konten(kuis, None, padding=False)
        kuis.mulai(deck, opsi)

    def buka_kelola(self, buka_dialog: bool = False) -> None:
        self._tampilkan_sidebar(True)
        halaman = ctk.CTkFrame(self.__area, fg_color="transparent")
        tema.kepala_halaman(
            halaman, "Kelola Soal", "Buat deck per mata kuliah, tambah soal, impor atau ekspor JSON."
        ).pack(anchor="w", pady=(0, 14))
        tab = TabDeck(halaman, self.__repo, on_data_changed=lambda: tab.refresh())
        tab.pack(fill="both", expand=True)
        self._pasang_konten(halaman, "kelola")
        if buka_dialog:
            self.after(120, tab.buka_dialog_deck)

    def buka_statistik(self) -> None:
        self._tampilkan_sidebar(True)
        halaman = ctk.CTkFrame(self.__area, fg_color="transparent")
        tema.kepala_halaman(
            halaman,
            "Statistik Belajar",
            f"Perkembangan belajarmu per {date.today().strftime('%d-%m-%Y')}.",
        ).pack(anchor="w", pady=(0, 14))
        TabStats(halaman, self.__repo).pack(fill="both", expand=True)
        self._pasang_konten(halaman, "statistik")


def jalankan_gui(db_path: str = "data/bagbugbag.db") -> None:
    app = BagBugBagApp(db_path=db_path)
    app.mainloop()

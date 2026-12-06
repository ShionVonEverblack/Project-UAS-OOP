"""Jendela utama aplikasi desktop Tkinter BagBugBag (Tugas Ibnu — Muhammad Ibnu Reza)."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from grader import TfidfGrader
from gui.tab_deck import TabDeck
from gui.tab_stats import TabStats
from gui.tab_study import TabStudy
from storage import Repository, isi_data_awal_jika_kosong


class BagBugBagApp(tk.Tk):
    """Main Window aplikasi desktop BagBugBag yang menyatukan seluruh tab."""

    def __init__(self, db_path: str = "data/bagbugbag.db") -> None:
        super().__init__()
        self.title("BagBugBag — Adaptive Learning Application")
        self.geometry("1080x700")
        self.minsize(940, 620)

        self.__repo = Repository(db_path)
        isi_data_awal_jika_kosong(self.__repo)

        self._atur_tema()
        self._bangun_layout()

    def _atur_tema(self) -> None:
        style = ttk.Style(self)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure("TNotebook.Tab", padding=(14, 6), font=("Segoe UI", 10, "bold"))
        style.configure("Header.TFrame", background="#0F2544")
        style.configure(
            "HeaderTitle.TLabel",
            background="#0F2544",
            foreground="#FFFFFF",
            font=("Segoe UI", 15, "bold"),
        )
        style.configure(
            "HeaderSub.TLabel",
            background="#0F2544",
            foreground="#E2C16B",
            font=("Segoe UI", 9),
        )

    def _bangun_layout(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        # Header Aplikasi
        header = ttk.Frame(self, style="Header.TFrame", padding=(16, 10))
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text="BagBugBag", style="HeaderTitle.TLabel").pack(side="left")
        ttk.Label(
            header,
            text="Adaptive Spaced Repetition (SM-2) & Automated Essay Grader",
            style="HeaderSub.TLabel",
        ).pack(side="left", padx=(12, 0))

        mode_ai = TfidfGrader().mode_mesin
        ttk.Label(
            header,
            text=f"AI Engine: {mode_ai}",
            style="HeaderSub.TLabel",
        ).pack(side="right")

        # Notebook berisi 3 tab utama
        self.__notebook = ttk.Notebook(self)
        self.__notebook.grid(row=1, column=0, sticky="nsew", padx=8, pady=8)

        self.__tab_deck = TabDeck(
            self.__notebook, self.__repo, on_data_changed=self.refresh_semua_tab
        )
        self.__tab_study = TabStudy(
            self.__notebook, self.__repo, on_data_changed=self.refresh_semua_tab
        )
        self.__tab_stats = TabStats(self.__notebook, self.__repo)

        self.__notebook.add(self.__tab_study, text="Sesi Belajar")
        self.__notebook.add(self.__tab_deck, text="Kelola Deck & Soal")
        self.__notebook.add(self.__tab_stats, text="Statistik & Pengingat")
        self.__notebook.bind("<<NotebookTabChanged>>", self._saat_ganti_tab)

        # Status Bar Bawah
        self.__var_status = tk.StringVar(
            value=f"Database SQLite aktif: {self.__repo.db_path}"
        )
        ttk.Label(
            self,
            textvariable=self.__var_status,
            relief="sunken",
            anchor="w",
            padding=(10, 4),
        ).grid(row=2, column=0, sticky="ew")

    def refresh_semua_tab(self) -> None:
        """Menyegarkan data pada seluruh tab secara seragam saat terjadi perubahan."""
        self.__tab_deck.refresh()
        self.__tab_study.refresh()
        self.__tab_stats.refresh()
        jumlah_deck = len(self.__repo.muat_semua_deck())
        self.__var_status.set(
            f"Database SQLite aktif: {self.__repo.db_path}  |  Total Deck: {jumlah_deck}"
        )

    def _saat_ganti_tab(self, _event: tk.Event) -> None:
        """Memastikan tab aktif selalu menampilkan data terbaru."""
        tab_aktif = self.__notebook.select()
        if tab_aktif == str(self.__tab_stats):
            self.__tab_stats.refresh()
        elif tab_aktif == str(self.__tab_deck):
            self.__tab_deck.refresh()
        elif tab_aktif == str(self.__tab_study):
            self.__tab_study.refresh()


def jalankan_gui(db_path: str = "data/bagbugbag.db") -> None:
    """Entry point untuk menjalankan aplikasi GUI Tkinter BagBugBag."""
    app = BagBugBagApp(db_path=db_path)
    app.mainloop()

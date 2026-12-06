"""Tab GUI Statistik, Kartu Tersulit, Ekspor & Pengingat (Tugas Ibnu — Muhammad Ibnu Reza)."""

from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from services import (
    AnalyticsService,
    ConsoleNotifier,
    ReminderService,
    WhatsAppNotifier,
)
from storage import Repository
from utils import catat_log_aktivitas
from utils.exceptions import BagBugBagError


class TabStats(ttk.Frame):
    """Tab dashboard performa belajar, ekspor CSV/JSON, dan cek pengingat harian."""

    def __init__(self, parent: tk.Misc, repository: Repository) -> None:
        super().__init__(parent, padding=12)
        self.__repo = repository
        self.__analytics = AnalyticsService(repository)
        self.__console_notifier = ConsoleNotifier(cetak_ke_layar=False)
        self.__reminder = ReminderService(
            repository=repository,
            notifier=WhatsAppNotifier(),
            fallback_notifier=self.__console_notifier,
        )

        self._bangun_ui()
        self.refresh()

    def _bangun_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        # === 1. RINGKASAN KPI GLOBAL ===
        box_kpi = ttk.LabelFrame(self, text="Ringkasan Performa Global", padding=10)
        box_kpi.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        self.__kpi_vars: dict[str, tk.StringVar] = {}
        daftar_kpi = [
            ("total_deck", "Total Deck"),
            ("total_kartu", "Total Kartu"),
            ("total_jatuh_tempo", "Jatuh Tempo"),
            ("total_review", "Total Review"),
            ("akurasi_global", "Akurasi Global"),
            ("rata_rata_skor_global", "Rata-rata Skor"),
        ]
        for idx, (key, judul) in enumerate(daftar_kpi):
            box_kpi.columnconfigure(idx, weight=1)
            kartu_kpi = ttk.Frame(box_kpi, padding=6, relief="groove")
            kartu_kpi.grid(row=0, column=idx, sticky="ew", padx=4)
            ttk.Label(kartu_kpi, text=judul, foreground="#475569").pack()
            var = tk.StringVar(value="-")
            ttk.Label(kartu_kpi, textvariable=var, font=("Segoe UI", 14, "bold")).pack()
            self.__kpi_vars[key] = var

        # === 2. TABEL RINCIAN PER DECK (KIRI) ===
        box_deck = ttk.LabelFrame(
            self,
            text="Performa per Deck (Klik baris untuk lihat kartu tersulit)",
            padding=8,
        )
        box_deck.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        box_deck.columnconfigure(0, weight=1)
        box_deck.rowconfigure(0, weight=1)

        self.__tree_deck = ttk.Treeview(
            box_deck,
            columns=("nama", "kartu", "due", "akurasi", "skor"),
            show="headings",
            selectmode="browse",
        )
        for col, teks, lebar, rata in [
            ("nama", "Nama Deck", 170, "w"),
            ("kartu", "Kartu", 55, "center"),
            ("due", "Due", 50, "center"),
            ("akurasi", "Akurasi", 75, "center"),
            ("skor", "Rata Skor", 75, "center"),
        ]:
            self.__tree_deck.heading(col, text=teks)
            self.__tree_deck.column(col, width=lebar, anchor=rata)
        self.__tree_deck.grid(row=0, column=0, sticky="nsew")
        self.__tree_deck.bind("<<TreeviewSelect>>", self._saat_pilih_deck)

        # === 3. TABEL KARTU TERSULIT (KANAN) ===
        box_sulit = ttk.LabelFrame(
            self, text="Top 5 Kartu Tersulit pada Deck Terpilih", padding=8
        )
        box_sulit.grid(row=1, column=1, sticky="nsew")
        box_sulit.columnconfigure(0, weight=1)
        box_sulit.rowconfigure(0, weight=1)

        self.__tree_sulit = ttk.Treeview(
            box_sulit,
            columns=("id", "salah", "ef", "topik", "teks"),
            show="headings",
        )
        for col, teks, lebar, rata in [
            ("id", "ID", 70, "center"),
            ("salah", "Salah", 62, "center"),
            ("ef", "EF", 50, "center"),
            ("topik", "Topik", 95, "w"),
            ("teks", "Pertanyaan", 210, "w"),
        ]:
            self.__tree_sulit.heading(col, text=teks)
            self.__tree_sulit.column(col, width=lebar, anchor=rata)
        self.__tree_sulit.grid(row=0, column=0, sticky="nsew")

        # === 4. BAR AKSI EKSPOR & PENGINGAT ===
        box_aksi = ttk.Frame(self)
        box_aksi.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))

        ttk.Button(box_aksi, text="Muat Ulang", command=self.refresh).pack(
            side="left", padx=(0, 8)
        )
        ttk.Button(
            box_aksi, text="Ekspor Riwayat (CSV)", command=lambda: self._ekspor("csv")
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            box_aksi, text="Ekspor Ringkasan (JSON)", command=lambda: self._ekspor("json")
        ).pack(side="left", padx=(0, 8))
        ttk.Button(
            box_aksi, text="Cek & Kirim Pengingat Harian", command=self._cek_pengingat
        ).pack(side="right")

    def refresh(self) -> None:
        """Memuat ulang KPI global, tabel performa deck, dan daftar kartu tersulit."""
        rekap = self.__analytics.ringkasan_performa()
        self.__kpi_vars["total_deck"].set(str(rekap["total_deck"]))
        self.__kpi_vars["total_kartu"].set(str(rekap["total_kartu"]))
        self.__kpi_vars["total_jatuh_tempo"].set(str(rekap["total_jatuh_tempo"]))
        self.__kpi_vars["total_review"].set(str(rekap["total_review"]))
        self.__kpi_vars["akurasi_global"].set(f"{rekap['akurasi_global']}%")
        self.__kpi_vars["rata_rata_skor_global"].set(str(rekap["rata_rata_skor_global"]))

        for item in self.__tree_deck.get_children():
            self.__tree_deck.delete(item)

        rincian = rekap["rincian_deck"]
        pertama_id: str | None = None
        if isinstance(rincian, list):
            for row in rincian:
                d_id = str(row["deck_id"])
                if pertama_id is None:
                    pertama_id = d_id
                self.__tree_deck.insert(
                    "",
                    "end",
                    iid=d_id,
                    values=(
                        row["nama"],
                        row["jumlah_kartu"],
                        row["jatuh_tempo"],
                        f"{row['akurasi']}%",
                        row["rata_rata_skor"],
                    ),
                )

        if pertama_id is not None:
            self.__tree_deck.selection_set(pertama_id)
            self._tampilkan_kartu_tersulit(pertama_id)
        else:
            for item in self.__tree_sulit.get_children():
                self.__tree_sulit.delete(item)

    def _saat_pilih_deck(self, _event: tk.Event) -> None:
        pilihan = self.__tree_deck.selection()
        if pilihan:
            self._tampilkan_kartu_tersulit(pilihan[0])

    def _tampilkan_kartu_tersulit(self, deck_id: str) -> None:
        for item in self.__tree_sulit.get_children():
            self.__tree_sulit.delete(item)

        for kartu in self.__analytics.kartu_tersulit(deck_id, batas=5):
            self.__tree_sulit.insert(
                "",
                "end",
                values=(
                    kartu.card_id,
                    f"{kartu.tingkat_kesalahan * 100:.0f}%",
                    f"{kartu.ease_factor:.2f}",
                    kartu.question.topik,
                    kartu.question.teks,
                ),
            )

    def _ekspor(self, fmt: str) -> None:
        ext = f".{fmt}"
        nama_awal = "riwayat_review.csv" if fmt == "csv" else "ringkasan_performa.json"
        path = filedialog.asksaveasfilename(
            title=f"Simpan Laporan ({fmt.upper()})",
            defaultextension=ext,
            initialfile=nama_awal,
            filetypes=[(f"{fmt.upper()} Files", f"*{ext}")],
        )
        if not path:
            return
        try:
            tujuan = self.__analytics.ekspor_laporan(path, format_ekspor=fmt)
            catat_log_aktivitas(f"GUI: Ekspor laporan {fmt.upper()} ke {tujuan}.")
            messagebox.showinfo(
                "Ekspor Berhasil", f"Laporan berhasil disimpan ke:\n{tujuan}"
            )
        except (BagBugBagError, ValueError, OSError) as err:
            messagebox.showerror("Ekspor Gagal", str(err))

    def _cek_pengingat(self) -> None:
        try:
            berhasil, kanal = self.__reminder.kirim_pengingat()
            pesan = (
                self.__console_notifier.riwayat_pesan[-1]
                if self.__console_notifier.riwayat_pesan
                else self.__reminder.susun_pesan_harian()
            )
            status = "Terkirim" if berhasil else "Gagal"
            messagebox.showinfo(
                f"Pengingat Harian ({status} via {kanal})",
                pesan,
            )
        except BagBugBagError as err:
            messagebox.showerror("Pengingat Gagal", str(err))

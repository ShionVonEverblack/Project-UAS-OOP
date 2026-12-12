from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox

import customtkinter as ctk

from gui import tema
from services import (
    AnalyticsService,
    ConsoleNotifier,
    ReminderService,
    WhatsAppNotifier,
)
from storage import Repository
from utils import catat_log_aktivitas
from utils.exceptions import BagBugBagError


class TabStats(ctk.CTkFrame):
    def __init__(self, parent: tk.Misc, repository: Repository) -> None:
        super().__init__(parent, fg_color="transparent")
        self.__repo = repository
        self.__analytics = AnalyticsService(repository)
        self.__console_notifier = ConsoleNotifier(cetak_ke_layar=False)
        self.__wa_notifier = WhatsAppNotifier()
        self.__reminder = ReminderService(
            repository=repository,
            notifier=self.__wa_notifier,
            fallback_notifier=self.__console_notifier,
        )

        self._bangun_ui()
        self.refresh()

    def _bangun_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=1)
        self.rowconfigure(1, weight=1)

        # ringkasan angka global
        box_kpi = ctk.CTkFrame(self, fg_color="transparent")
        box_kpi.grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 10))

        self.__kpi_vars: dict[str, tk.StringVar] = {}
        daftar_kpi = [
            ("total_deck", "Total Deck", tema.NAVY),
            ("total_kartu", "Total Kartu", tema.NAVY),
            ("total_jatuh_tempo", "Jatuh Tempo", tema.MERAH),
            ("total_review", "Total Review", tema.NAVY),
            ("akurasi_global", "Akurasi Global", tema.HIJAU),
            ("rata_rata_skor_global", "Rata-rata Skor", tema.BIRU),
        ]
        for idx, (key, judul, warna) in enumerate(daftar_kpi):
            box_kpi.columnconfigure(idx, weight=1)
            kartu_kpi = tema.kartu(box_kpi)
            kartu_kpi.grid(row=0, column=idx, sticky="ew", padx=(0 if idx == 0 else 5, 0 if idx == 5 else 5))
            tema.label(kartu_kpi, judul, True, font=tema.font(12)).pack(pady=(10, 0))
            var = tk.StringVar(value="-")
            ctk.CTkLabel(
                kartu_kpi, textvariable=var, font=tema.font(26, True), text_color=warna
            ).pack(pady=(0, 10))
            self.__kpi_vars[key] = var

        # tabel performa per deck
        box_deck = tema.kartu(self)
        box_deck.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        box_deck.columnconfigure(0, weight=1)
        box_deck.rowconfigure(2, weight=1)
        tema.judul_kartu(box_deck, "Performa per Deck").grid(
            row=0, column=0, sticky="w", padx=14, pady=(10, 0)
        )
        tema.label(box_deck, "Klik baris untuk melihat kartu tersulit", True, font=tema.font(12)).grid(
            row=1, column=0, sticky="w", padx=14, pady=(0, 4)
        )
        wadah_deck, self.__tree_deck = tema.buat_tabel(
            box_deck,
            [
                ("nama", "Nama Deck", 190, "w"),
                ("kartu", "Kartu", 55, "center"),
                ("due", "Due", 48, "center"),
                ("akurasi", "Akurasi", 80, "center"),
                ("skor", "Rata Skor", 90, "center"),
            ],
        )
        wadah_deck.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))
        self.__tree_deck.bind("<<TreeviewSelect>>", self._saat_pilih_deck)

        # tabel 5 kartu tersulit
        box_sulit = tema.kartu(self)
        box_sulit.grid(row=1, column=1, sticky="nsew")
        box_sulit.columnconfigure(0, weight=1)
        box_sulit.rowconfigure(2, weight=1)
        tema.judul_kartu(box_sulit, "Top 5 Kartu Tersulit").grid(
            row=0, column=0, sticky="w", padx=14, pady=(10, 0)
        )
        tema.label(box_sulit, "Pada deck yang dipilih di sebelah kiri", True, font=tema.font(12)).grid(
            row=1, column=0, sticky="w", padx=14, pady=(0, 4)
        )
        wadah_sulit, self.__tree_sulit = tema.buat_tabel(
            box_sulit,
            [
                ("id", "ID", 90, "center"),
                ("salah", "Salah", 62, "center"),
                ("ef", "EF", 50, "center"),
                ("topik", "Topik", 115, "w"),
                ("teks", "Pertanyaan", 210, "w"),
            ],
        )
        wadah_sulit.grid(row=2, column=0, sticky="nsew", padx=10, pady=(0, 10))

        # tombol ekspor dan pengingat
        box_aksi = ctk.CTkFrame(self, fg_color="transparent")
        box_aksi.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(10, 0))
        box_aksi.columnconfigure(0, weight=1)

        bar_tombol = ctk.CTkFrame(box_aksi, fg_color="transparent")
        bar_tombol.grid(row=0, column=0, sticky="ew")

        tema.tombol(bar_tombol, "Muat Ulang", self.refresh, "sekunder", width=110).pack(
            side="left", padx=(0, 8)
        )
        tema.tombol(
            bar_tombol, "Ekspor Riwayat (CSV)", lambda: self._ekspor("csv"), "utama", width=170
        ).pack(side="left", padx=(0, 8))
        tema.tombol(
            bar_tombol, "Ekspor Ringkasan (JSON)", lambda: self._ekspor("json"), "utama", width=190
        ).pack(side="left", padx=(0, 8))
        tema.tombol(
            bar_tombol, "Cek & Kirim Pengingat Harian", self._cek_pengingat, "aksen", width=230
        ).pack(side="right")

        if self.__wa_notifier.is_terkonfigurasi:
            teks_kanal, warna_kanal, latar_kanal, ikon_kanal = (
                "Kanal: WhatsApp API aktif",
                tema.HIJAU,
                tema.HIJAU_MUDA,
                "check",
            )
        else:
            teks_kanal, warna_kanal, latar_kanal, ikon_kanal = (
                "Kanal: Console Fallback (WA API belum diset)",
                "#B7791F",
                tema.EMAS_MUDA,
                "bell",
            )
        tema.lencana(box_aksi, teks_kanal, warna_kanal, latar_kanal, ikon_kanal).grid(
            row=1, column=0, sticky="e", pady=(6, 0)
        )

    def refresh(self) -> None:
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

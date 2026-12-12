from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import filedialog, messagebox

import customtkinter as ctk

from gui import tema
from models import (
    Deck,
    KataKunci,
    MultipleChoice,
    Rubrik,
    ShortEssay,
    TrueFalse,
)
from storage import Repository
from utils import catat_log_aktivitas, ekspor_deck_json, impor_deck_json
from utils.exceptions import BagBugBagError, DatabaseError


class TabDeck(ctk.CTkFrame):
    def __init__(
        self,
        parent: tk.Misc,
        repository: Repository,
        on_data_changed: Callable[[], None],
    ) -> None:
        super().__init__(parent, fg_color="transparent")
        self.__repo = repository
        self.__on_data_changed = on_data_changed
        self.__daftar_deck: list[Deck] = []
        self.__deck_aktif: Deck | None = None

        self._bangun_ui()
        self.refresh()

    def _bangun_ui(self) -> None:
        self.columnconfigure(0, weight=2, uniform="panel")
        self.columnconfigure(1, weight=3, uniform="panel")
        self.rowconfigure(0, weight=1)

        # panel kiri: daftar deck
        frame_kiri = tema.kartu(self)
        frame_kiri.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        frame_kiri.columnconfigure(0, weight=1)
        frame_kiri.rowconfigure(1, weight=1)
        tema.judul_kartu(frame_kiri, "Daftar Deck Materi").grid(
            row=0, column=0, sticky="w", padx=14, pady=(10, 4)
        )

        wadah_deck, self.__tree_deck = tema.buat_tabel(
            frame_kiri,
            [
                ("kartu", "Soal", 46, "center"),
                ("due", "Due", 46, "center"),
            ],
        )
        # baris induk = mata kuliah, anaknya = deck
        self.__tree_deck.configure(show="tree headings")
        self.__tree_deck.heading("#0", text="Mata Kuliah / Deck", anchor="w")
        self.__tree_deck.column("#0", width=tema.px(200), stretch=True)
        self.__tree_deck.column("kartu", stretch=False)
        self.__tree_deck.column("due", stretch=False)
        self.__tree_deck.tag_configure("mk", font=tema.font_tabel(tebal=True), foreground=tema.NAVY)
        wadah_deck.grid(row=1, column=0, sticky="nsew", padx=10)
        self.__tree_deck.bind("<<TreeviewSelect>>", self._saat_pilih_deck)

        btn_deck = ctk.CTkFrame(frame_kiri, fg_color="transparent")
        btn_deck.grid(row=2, column=0, sticky="ew", padx=10, pady=10)
        btn_deck.columnconfigure((0, 1), weight=1)
        tema.tombol(btn_deck, "Deck Baru", self.buka_dialog_deck, "aksen", nama_ikon="plus").grid(
            row=0, column=0, sticky="ew", padx=(0, 4), pady=(0, 6)
        )
        tema.tombol(btn_deck, "Hapus Deck", self._hapus_deck, "bahaya", nama_ikon="trash").grid(
            row=0, column=1, sticky="ew", padx=(4, 0), pady=(0, 6)
        )
        tema.tombol(btn_deck, "Impor JSON", self._impor_deck, "sekunder", nama_ikon="file-import").grid(
            row=1, column=0, sticky="ew", padx=(0, 4)
        )
        tema.tombol(btn_deck, "Ekspor JSON", self._ekspor_deck, "sekunder", nama_ikon="file-export").grid(
            row=1, column=1, sticky="ew", padx=(4, 0)
        )

        # panel kanan: daftar kartu & form soal
        frame_kanan = ctk.CTkFrame(self, fg_color="transparent")
        frame_kanan.grid(row=0, column=1, sticky="nsew")
        frame_kanan.columnconfigure(0, weight=1)
        frame_kanan.rowconfigure(0, weight=1)

        # daftar kartu di deck terpilih
        box_kartu = tema.kartu(frame_kanan)
        box_kartu.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        box_kartu.columnconfigure(0, weight=1)
        box_kartu.rowconfigure(1, weight=1)
        tema.judul_kartu(box_kartu, "Daftar Kartu dalam Deck").grid(
            row=0, column=0, sticky="w", padx=14, pady=(10, 4)
        )

        wadah_kartu, self.__tree_kartu = tema.buat_tabel(
            box_kartu,
            [
                ("id", "ID", 90, "center"),
                ("tipe", "Tipe", 120, "center"),
                ("topik", "Topik", 110, "w"),
                ("ef", "EF", 50, "center"),
                ("due", "Jatuh Tempo", 105, "center"),
                ("teks", "Pertanyaan", 240, "w"),
            ],
            tinggi=5,
        )
        wadah_kartu.grid(row=1, column=0, sticky="nsew", padx=10)
        self.__tree_kartu.bind("<Double-1>", self._lihat_detail_kartu)

        bar_kartu = ctk.CTkFrame(box_kartu, fg_color="transparent")
        bar_kartu.grid(row=2, column=0, sticky="ew", padx=14, pady=8)
        self.__lbl_info_deck = tema.label(bar_kartu, "Pilih deck di panel kiri.", True)
        self.__lbl_info_deck.pack(side="left")
        tema.tombol(
            bar_kartu, "Hapus Kartu Terpilih", self._hapus_kartu, "bahaya", width=170
        ).pack(side="right")
        tema.tombol(
            bar_kartu, "Lihat Detail", self._lihat_detail_kartu, "sekunder", width=120
        ).pack(side="right", padx=(0, 8))

        # form tambah soal baru
        box_form = tema.kartu(frame_kanan)
        box_form.grid(row=1, column=0, sticky="ew")
        box_form.columnconfigure(1, weight=1)
        box_form.columnconfigure(3, weight=1)
        tema.judul_kartu(box_form, "Tambah Soal Baru ke Deck Terpilih").grid(
            row=0, column=0, columnspan=4, sticky="w", padx=14, pady=(10, 4)
        )

        tema.label(box_form, "Tipe Soal").grid(row=1, column=0, sticky="w", padx=(14, 6))
        self.__combo_tipe = tema.pilihan(
            box_form,
            ("Pilihan Ganda", "Benar/Salah", "Esai Singkat"),
            width=150,
            command=self._render_form_spesifik,
        )
        self.__combo_tipe.set("Pilihan Ganda")
        self.__combo_tipe.grid(row=1, column=1, sticky="ew", padx=(0, 14), pady=3)

        tema.label(box_form, "Topik").grid(row=1, column=2, sticky="w", padx=(0, 6))
        self.__entry_topik = tema.isian(box_form)
        self.__entry_topik.insert(0, "Umum")
        self.__entry_topik.grid(row=1, column=3, sticky="ew", padx=(0, 14), pady=3)

        tema.label(box_form, "Pertanyaan").grid(row=2, column=0, sticky="w", padx=(14, 6))
        self.__entry_teks = tema.isian(box_form)
        self.__entry_teks.grid(row=2, column=1, columnspan=2, sticky="ew", padx=(0, 14), pady=3)

        frame_sulit = ctk.CTkFrame(box_form, fg_color="transparent")
        frame_sulit.grid(row=2, column=3, sticky="ew", padx=(0, 14), pady=3)
        tema.label(frame_sulit, "Kesulitan (1-5)").pack(side="left")
        self.__combo_kesulitan = tema.pilihan(frame_sulit, ("1", "2", "3", "4", "5"), width=70)
        self.__combo_kesulitan.set("2")
        self.__combo_kesulitan.pack(side="right")

        # input khusus sesuai tipe soal
        self.__frame_spesifik = ctk.CTkFrame(box_form, fg_color="transparent")
        self.__frame_spesifik.grid(row=3, column=0, columnspan=4, sticky="ew", padx=14, pady=(4, 4))
        self.__frame_spesifik.columnconfigure(1, weight=1)
        self.__frame_spesifik.columnconfigure(3, weight=1)

        tema.tombol(
            box_form, "Simpan Soal ke Deck", self._simpan_soal, "utama", width=180
        ).grid(row=4, column=0, columnspan=4, sticky="e", padx=14, pady=(2, 12))

        self._render_form_spesifik()

    def _render_form_spesifik(self, _pilihan: str | None = None) -> None:
        for widget in self.__frame_spesifik.winfo_children():
            widget.destroy()

        tipe = self.__combo_tipe.get()
        if tipe == "Pilihan Ganda":
            self.__opsi_entries: dict[str, ctk.CTkEntry] = {}
            for idx, label in enumerate(("A", "B", "C", "D")):
                r, c = divmod(idx, 2)
                teks_lbl = f"Opsi {label}" if label != "D" else "Opsi D (opsional)"
                tema.label(self.__frame_spesifik, teks_lbl).grid(
                    row=r, column=c * 2, sticky="w", pady=3
                )
                ent = tema.isian(self.__frame_spesifik)
                ent.grid(row=r, column=c * 2 + 1, sticky="ew", padx=(6, 12), pady=3)
                self.__opsi_entries[label] = ent

            tema.label(self.__frame_spesifik, "Kunci Benar").grid(
                row=2, column=0, sticky="w", pady=3
            )
            self.__combo_kunci_pg = tema.pilihan(self.__frame_spesifik, ("A", "B", "C", "D"), width=80)
            self.__combo_kunci_pg.set("A")
            self.__combo_kunci_pg.grid(row=2, column=1, sticky="w", padx=(6, 0), pady=3)

        elif tipe == "Benar/Salah":
            tema.label(self.__frame_spesifik, "Kunci Pernyataan").grid(
                row=0, column=0, sticky="w", pady=6
            )
            self.__var_kunci_tf = tk.StringVar(value="Benar")
            opsi_tf = ctk.CTkFrame(self.__frame_spesifik, fg_color="transparent")
            opsi_tf.grid(row=0, column=1, sticky="w", padx=(6, 0), pady=6)
            for teks_opsi in ("Benar", "Salah"):
                ctk.CTkRadioButton(
                    opsi_tf,
                    text=f"{teks_opsi} ({'True' if teks_opsi == 'Benar' else 'False'})",
                    variable=self.__var_kunci_tf,
                    value=teks_opsi,
                    text_color=tema.TEKS,
                    fg_color=tema.NAVY,
                    hover_color=tema.NAVY_HOVER,
                ).pack(side="left", padx=(0, 18))

        else:
            tema.label(self.__frame_spesifik, "Jawaban Acuan").grid(
                row=0, column=0, sticky="w", pady=3
            )
            self.__entry_acuan = tema.isian(self.__frame_spesifik)
            self.__entry_acuan.grid(
                row=0, column=1, columnspan=3, sticky="ew", padx=(6, 0), pady=3
            )

            tema.label(self.__frame_spesifik, "Kata Kunci Rubrik").grid(
                row=1, column=0, sticky="w", pady=3
            )
            self.__entry_katakunci = tema.isian(self.__frame_spesifik)
            self.__entry_katakunci.grid(
                row=1, column=1, columnspan=3, sticky="ew", padx=(6, 0), pady=3
            )
            tema.label(
                self.__frame_spesifik,
                "Format: kata:bobot dipisah koma (contoh: enkapsulasi:0.6, setter:0.4). Bobot default 1.0.",
                True,
                font=tema.font(12),
            ).grid(row=2, column=1, columnspan=3, sticky="w", padx=(6, 0))

    def refresh(self) -> None:
        id_sebelumnya = self.__deck_aktif.deck_id if self.__deck_aktif else None
        self.__daftar_deck = self.__repo.muat_semua_deck()

        for item in self.__tree_deck.get_children():
            self.__tree_deck.delete(item)

        for deck in self.__daftar_deck:
            induk = f"mk::{deck.mata_kuliah}"
            if not self.__tree_deck.exists(induk):
                self.__tree_deck.insert(
                    "", "end", iid=induk, text=deck.mata_kuliah, open=True, tags=("mk",)
                )
            due = sum(1 for k in deck if k.is_jatuh_tempo())
            self.__tree_deck.insert(
                induk, "end", iid=deck.deck_id, text=deck.nama, values=(len(deck), due)
            )

        target_id = id_sebelumnya
        if target_id not in {d.deck_id for d in self.__daftar_deck}:
            target_id = self.__daftar_deck[0].deck_id if self.__daftar_deck else None

        if target_id is not None:
            self.__tree_deck.selection_set(target_id)
            self._tampilkan_kartu_deck(target_id)
        else:
            self.__deck_aktif = None
            self._bersihkan_tabel_kartu()

    def _saat_pilih_deck(self, _event: tk.Event) -> None:
        pilihan = self.__tree_deck.selection()
        if pilihan and not pilihan[0].startswith("mk::"):
            self._tampilkan_kartu_deck(pilihan[0])

    def _tampilkan_kartu_deck(self, deck_id: str) -> None:
        self.__deck_aktif = self.__repo.muat_deck(deck_id)
        self._bersihkan_tabel_kartu()
        if self.__deck_aktif is None:
            return

        self.__lbl_info_deck.configure(
            text=f"Deck aktif: {self.__deck_aktif.nama} ({len(self.__deck_aktif)} kartu)"
        )
        for kartu in self.__deck_aktif:
            soal = kartu.question
            self.__tree_kartu.insert(
                "",
                "end",
                iid=kartu.card_id,
                values=(
                    kartu.card_id,
                    soal.tipe(),
                    soal.topik,
                    f"{kartu.ease_factor:.2f}",
                    kartu.due_date.isoformat(),
                    soal.teks,
                ),
            )

    def _bersihkan_tabel_kartu(self) -> None:
        for item in self.__tree_kartu.get_children():
            self.__tree_kartu.delete(item)
        self.__lbl_info_deck.configure(text="Belum ada deck yang dipilih.")

    def _lihat_detail_kartu(self, event: tk.Event | None = None) -> None:
        if event is not None and not self.__tree_kartu.identify_row(event.y):
            return
        pilihan = self.__tree_kartu.selection()
        if self.__deck_aktif is None or not pilihan:
            if event is None:
                messagebox.showwarning("Peringatan", "Pilih kartu yang ingin dilihat detailnya.")
            return

        card_id = pilihan[0]
        try:
            kartu = self.__deck_aktif.ambil_kartu(card_id)
        except BagBugBagError as err:
            messagebox.showerror("Kartu Tidak Ditemukan", str(err))
            return

        soal = kartu.question
        nama_tipe = {
            "multiple_choice": "Pilihan Ganda",
            "true_false": "Benar / Salah",
            "short_essay": "Esai Singkat",
        }

        dialog = ctk.CTkToplevel(self)
        dialog.title(f"Detail Kartu — {kartu.card_id}")
        dialog.geometry("560x480")
        dialog.minsize(480, 380)
        dialog.configure(fg_color=tema.LATAR)
        dialog.transient(self.winfo_toplevel())
        dialog.after(150, dialog.grab_set)

        dialog.columnconfigure(0, weight=1)
        dialog.rowconfigure(0, weight=1)

        badan = ctk.CTkScrollableFrame(dialog, fg_color="transparent")
        badan.grid(row=0, column=0, sticky="nsew", padx=16, pady=(14, 8))
        badan.columnconfigure(0, weight=1)

        lencana = ctk.CTkFrame(badan, fg_color="transparent")
        lencana.pack(fill="x", pady=(0, 10))
        tema.lencana(lencana, nama_tipe.get(soal.tipe(), soal.tipe()), tema.NAVY, tema.NAVY_MUDA).pack(
            side="left"
        )
        tema.lencana(lencana, soal.topik, "#7C3AED", "#F1EAFE").pack(side="left", padx=6)
        tema.lencana(
            lencana,
            f"Kesulitan {soal.tingkat_kesulitan}/5",
            "#B7791F",
            tema.EMAS_MUDA,
        ).pack(side="left")

        box_info = tema.kartu(badan)
        box_info.pack(fill="x", pady=(0, 10))
        info_status = (
            f"ID: {kartu.card_id}  ·  EF: {kartu.ease_factor:.2f}  ·  "
            f"Interval: {kartu.interval} hari  ·  Repetisi: {kartu.repetitions}\n"
            f"Jatuh Tempo: {kartu.due_date.isoformat()}  ·  "
            f"Salah: {kartu.total_salah}/{kartu.total_reviews} review"
        )
        tema.label(box_info, info_status, True, font=tema.font(12), justify="left").pack(
            anchor="w", padx=14, pady=10
        )

        box_soal = tema.kartu(badan)
        box_soal.pack(fill="x", pady=(0, 10))
        tema.judul_kartu(box_soal, "Pertanyaan").pack(anchor="w", padx=14, pady=(12, 4))
        tema.label(
            box_soal, soal.teks, font=tema.font(14, True), justify="left", wraplength=480
        ).pack(anchor="w", padx=14, pady=(0, 12))

        box_kunci = tema.kartu(badan)
        box_kunci.pack(fill="x")
        if isinstance(soal, MultipleChoice):
            tema.judul_kartu(box_kunci, "Opsi & Kunci Jawaban").pack(anchor="w", padx=14, pady=(12, 6))
            for label, isi in soal.opsi.items():
                adalah_kunci = label == soal.kunci_jawaban
                teks_opsi = f"{label}. {isi}" + ("  [Kunci Benar]" if adalah_kunci else "")
                ctk.CTkLabel(
                    box_kunci,
                    text=teks_opsi,
                    font=tema.font(13, adalah_kunci),
                    text_color=tema.HIJAU if adalah_kunci else tema.TEKS,
                    anchor="w",
                    justify="left",
                    wraplength=480,
                ).pack(anchor="w", padx=14, pady=2)
            ctk.CTkFrame(box_kunci, fg_color="transparent", height=8).pack()
        elif isinstance(soal, TrueFalse):
            tema.judul_kartu(box_kunci, "Kunci Jawaban").pack(anchor="w", padx=14, pady=(12, 6))
            teks_kunci = "Benar (True)" if soal.kunci_jawaban else "Salah (False)"
            ctk.CTkLabel(
                box_kunci,
                text=f"Kunci Jawaban: {teks_kunci}",
                font=tema.font(13, True),
                text_color=tema.HIJAU,
                anchor="w",
            ).pack(anchor="w", padx=14, pady=(0, 12))
        elif isinstance(soal, ShortEssay):
            tema.judul_kartu(box_kunci, "Rubrik Penilaian").pack(anchor="w", padx=14, pady=(12, 6))
            tema.label(box_kunci, "Jawaban Acuan:", font=tema.font(12, True)).pack(
                anchor="w", padx=14
            )
            tema.label(
                box_kunci,
                soal.rubrik.jawaban_acuan,
                font=tema.font(13),
                justify="left",
                wraplength=480,
            ).pack(anchor="w", padx=14, pady=(2, 8))
            tema.label(box_kunci, "Kata Kunci:", font=tema.font(12, True)).pack(
                anchor="w", padx=14
            )
            for item in soal.rubrik.kata_kunci:
                tema.label(
                    box_kunci,
                    f"• {item.kata} — bobot {item.bobot:g}",
                    font=tema.font(13),
                    justify="left",
                    wraplength=470,
                ).pack(anchor="w", padx=20, pady=1)
            ctk.CTkFrame(box_kunci, fg_color="transparent", height=8).pack()

        bawah = ctk.CTkFrame(dialog, fg_color="transparent")
        bawah.grid(row=1, column=0, sticky="ew", padx=16, pady=(0, 14))
        tema.tombol(bawah, "Tutup", dialog.destroy, "utama", width=100).pack(side="right")

    def buka_dialog_deck(self) -> None:
        dialog = ctk.CTkToplevel(self)
        dialog.title("Buat Deck Baru")
        dialog.resizable(False, False)
        dialog.configure(fg_color=tema.LATAR)
        dialog.transient(self.winfo_toplevel())
        induk = self.winfo_toplevel()
        dialog.geometry(f"+{induk.winfo_rootx() + 360}+{induk.winfo_rooty() + 220}")
        # grab_set langsung gagal di Linux selama jendela belum tampil
        dialog.after(150, dialog.grab_set)

        frame = ctk.CTkFrame(dialog, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=20, pady=16)

        tema.label(frame, "Mata Kuliah").grid(row=0, column=0, sticky="w", pady=6)
        combo_mk = tema.pilihan(frame, self.__repo.daftar_mata_kuliah(), width=280, state="normal")
        combo_mk.set(self.__deck_aktif.mata_kuliah if self.__deck_aktif else "")
        combo_mk.grid(row=0, column=1, pady=6, padx=(10, 0))
        tema.label(frame, "Pilih yang ada atau ketik mata kuliah baru.", True, font=tema.font(12)).grid(
            row=1, column=1, sticky="w", padx=(10, 0)
        )

        tema.label(frame, "Nama Deck").grid(row=2, column=0, sticky="w", pady=6)
        ent_nama = tema.isian(frame, width=280, placeholder_text="contoh: Bab 3 Inheritance")
        ent_nama.grid(row=2, column=1, pady=6, padx=(10, 0))
        ent_nama.after(200, ent_nama.focus_set)

        tema.label(frame, "Deskripsi").grid(row=3, column=0, sticky="w", pady=6)
        ent_desk = tema.isian(frame, width=280)
        ent_desk.grid(row=3, column=1, pady=6, padx=(10, 0))

        def simpan() -> None:
            try:
                deck_baru = Deck(
                    nama=ent_nama.get(), deskripsi=ent_desk.get(), mata_kuliah=combo_mk.get()
                )
                self.__repo.simpan_deck(deck_baru)
                catat_log_aktivitas(f"GUI: Membuat deck baru '{deck_baru.nama}'.")
                self.__deck_aktif = deck_baru
                dialog.destroy()
                self.__on_data_changed()
            except (BagBugBagError, ValueError) as err:
                messagebox.showerror("Gagal Membuat Deck", str(err), parent=dialog)

        bar = ctk.CTkFrame(frame, fg_color="transparent")
        bar.grid(row=4, column=0, columnspan=2, sticky="e", pady=(12, 0))
        tema.tombol(bar, "Batal", dialog.destroy, "sekunder", width=90).pack(side="left", padx=(0, 8))
        tema.tombol(bar, "Simpan", simpan, "utama", width=90).pack(side="left")

    def _hapus_deck(self) -> None:
        if self.__deck_aktif is None:
            messagebox.showwarning("Peringatan", "Pilih deck yang ingin dihapus terlebih dahulu.")
            return
        nama = self.__deck_aktif.nama
        if not messagebox.askyesno(
            "Konfirmasi Hapus",
            f"Hapus deck '{nama}' beserta seluruh kartu dan riwayat review-nya?",
        ):
            return
        try:
            self.__repo.hapus_deck(self.__deck_aktif.deck_id)
            catat_log_aktivitas(f"GUI: Menghapus deck '{nama}'.")
            self.__deck_aktif = None
            self.__on_data_changed()
        except BagBugBagError as err:
            messagebox.showerror("Error Database", str(err))

    def _hapus_kartu(self) -> None:
        pilihan = self.__tree_kartu.selection()
        if self.__deck_aktif is None or not pilihan:
            messagebox.showwarning("Peringatan", "Pilih kartu yang ingin dihapus.")
            return
        card_id = pilihan[0]
        if not messagebox.askyesno("Konfirmasi", f"Hapus kartu '{card_id}' dari deck ini?"):
            return
        try:
            self.__deck_aktif.hapus_kartu(card_id)
            self.__repo.hapus_kartu(card_id)
            catat_log_aktivitas(f"GUI: Menghapus kartu '{card_id}'.")
            self.__on_data_changed()
        except BagBugBagError as err:
            messagebox.showerror("Gagal Menghapus Kartu", str(err))

    def _simpan_soal(self) -> None:
        if self.__deck_aktif is None:
            messagebox.showwarning("Peringatan", "Buat atau pilih Deck terlebih dahulu.")
            return

        tipe = self.__combo_tipe.get()
        teks = self.__entry_teks.get()
        topik = self.__entry_topik.get().strip() or "Umum"

        try:
            kesulitan = int(self.__combo_kesulitan.get())
            if tipe == "Pilihan Ganda":
                opsi = {
                    label: ent.get().strip()
                    for label, ent in self.__opsi_entries.items()
                    if ent.get().strip()
                }
                soal = MultipleChoice(
                    teks=teks,
                    opsi=opsi,
                    kunci_jawaban=self.__combo_kunci_pg.get(),
                    topik=topik,
                    tingkat_kesulitan=kesulitan,
                )
            elif tipe == "Benar/Salah":
                soal = TrueFalse(
                    teks=teks,
                    kunci_jawaban=self.__var_kunci_tf.get() == "Benar",
                    topik=topik,
                    tingkat_kesulitan=kesulitan,
                )
            else:
                daftar_kk = self._parse_kata_kunci(self.__entry_katakunci.get())
                rubrik = Rubrik(jawaban_acuan=self.__entry_acuan.get(), kata_kunci=daftar_kk)
                soal = ShortEssay(
                    teks=teks,
                    rubrik=rubrik,
                    topik=topik,
                    tingkat_kesulitan=kesulitan,
                )

            kartu = self.__deck_aktif.tambah_soal(soal)
            self.__repo.simpan_kartu(self.__deck_aktif.deck_id, kartu)
            catat_log_aktivitas(
                f"GUI: Menambah soal {soal.tipe()} ({kartu.card_id}) ke '{self.__deck_aktif.nama}'."
            )
            self.__entry_teks.delete(0, "end")
            self._render_form_spesifik()
            self.__on_data_changed()
            messagebox.showinfo(
                "Berhasil",
                f"Kartu baru '{kartu.card_id}' berhasil ditambahkan ke '{self.__deck_aktif.nama}'.",
            )
        except (BagBugBagError, ValueError) as err:
            messagebox.showerror("Input Soal Tidak Valid", str(err))

    @staticmethod
    def _parse_kata_kunci(teks_mentah: str) -> tuple[KataKunci, ...]:
        # pecah format "kata:bobot" yang dipisah koma
        hasil: list[KataKunci] = []
        for potongan in teks_mentah.split(","):
            segmen = potongan.strip()
            if not segmen:
                continue
            if ":" in segmen:
                kata_str, bobot_str = segmen.rsplit(":", 1)
                hasil.append(KataKunci(kata=kata_str.strip(), bobot=float(bobot_str.strip())))
            else:
                hasil.append(KataKunci(kata=segmen, bobot=1.0))
        return tuple(hasil)

    def _impor_deck(self) -> None:
        path = filedialog.askopenfilename(
            title="Pilih File JSON Deck",
            filetypes=[("JSON Files", "*.json"), ("All Files", "*.*")],
        )
        if not path:
            return
        try:
            deck = impor_deck_json(path)
            try:
                self.__repo.simpan_deck(deck)
            except DatabaseError:
                # ID di file sudah dipakai akun lain: simpan sebagai salinan ber-ID baru
                deck = deck.salin_dengan_id_baru()
                self.__repo.simpan_deck(deck)
            catat_log_aktivitas(f"GUI: Mengimpor deck '{deck.nama}' dari {path}.")
            self.__deck_aktif = deck
            self.__on_data_changed()
            messagebox.showinfo("Impor Berhasil", f"Berhasil mengimpor {deck}.")
        except (BagBugBagError, ValueError, OSError) as err:
            messagebox.showerror("Impor Gagal", str(err))

    def _ekspor_deck(self) -> None:
        if self.__deck_aktif is None:
            messagebox.showwarning("Peringatan", "Pilih deck yang akan diekspor.")
            return
        path = filedialog.asksaveasfilename(
            title="Simpan Deck sebagai JSON",
            defaultextension=".json",
            initialfile=f"{self.__deck_aktif.deck_id}.json",
            filetypes=[("JSON Files", "*.json")],
        )
        if not path:
            return
        try:
            tujuan = ekspor_deck_json(self.__deck_aktif, path)
            catat_log_aktivitas(f"GUI: Mengekspor deck '{self.__deck_aktif.nama}' ke {tujuan}.")
            messagebox.showinfo("Ekspor Berhasil", f"Deck berhasil disimpan ke:\n{tujuan}")
        except (BagBugBagError, OSError) as err:
            messagebox.showerror("Ekspor Gagal", str(err))
from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import filedialog, messagebox, ttk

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
from utils.exceptions import BagBugBagError


class TabDeck(ttk.Frame):
    """Tab manajemen Deck, bank soal 3 tipe, rubrik esai, serta impor/ekspor JSON."""

    def __init__(
        self,
        parent: tk.Misc,
        repository: Repository,
        on_data_changed: Callable[[], None],
    ) -> None:
        super().__init__(parent, padding=12)
        self.__repo = repository
        self.__on_data_changed = on_data_changed
        self.__daftar_deck: list[Deck] = []
        self.__deck_aktif: Deck | None = None

        self._bangun_ui()
        self.refresh()

    def _bangun_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.columnconfigure(1, weight=2)
        self.rowconfigure(0, weight=1)

        # === PANEL KIRI: DAFTAR DECK ===
        frame_kiri = ttk.LabelFrame(self, text="Daftar Deck Materi", padding=8)
        frame_kiri.grid(row=0, column=0, sticky="nsew", padx=(0, 8))
        frame_kiri.columnconfigure(0, weight=1)
        frame_kiri.rowconfigure(0, weight=1)

        self.__tree_deck = ttk.Treeview(
            frame_kiri,
            columns=("nama", "kartu", "due"),
            show="headings",
            selectmode="browse",
        )
        self.__tree_deck.heading("nama", text="Nama Deck")
        self.__tree_deck.heading("kartu", text="Kartu")
        self.__tree_deck.heading("due", text="Due")
        self.__tree_deck.column("nama", width=180, anchor="w")
        self.__tree_deck.column("kartu", width=55, anchor="center")
        self.__tree_deck.column("due", width=55, anchor="center")
        self.__tree_deck.grid(row=0, column=0, sticky="nsew")
        self.__tree_deck.bind("<<TreeviewSelect>>", self._saat_pilih_deck)

        scroll_deck = ttk.Scrollbar(
            frame_kiri, orient="vertical", command=self.__tree_deck.yview
        )
        self.__tree_deck.configure(yscrollcommand=scroll_deck.set)
        scroll_deck.grid(row=0, column=1, sticky="ns")

        btn_deck = ttk.Frame(frame_kiri)
        btn_deck.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(8, 0))
        btn_deck.columnconfigure((0, 1), weight=1)

        ttk.Button(btn_deck, text="+ Deck Baru", command=self._buka_dialog_deck).grid(
            row=0, column=0, sticky="ew", padx=(0, 4), pady=(0, 4)
        )
        ttk.Button(btn_deck, text="Hapus Deck", command=self._hapus_deck).grid(
            row=0, column=1, sticky="ew", padx=(4, 0), pady=(0, 4)
        )
        ttk.Button(btn_deck, text="Impor JSON", command=self._impor_deck).grid(
            row=1, column=0, sticky="ew", padx=(0, 4)
        )
        ttk.Button(btn_deck, text="Ekspor JSON", command=self._ekspor_deck).grid(
            row=1, column=1, sticky="ew", padx=(4, 0)
        )

        # === PANEL KANAN: KARTU & FORM TAMBAH SOAL ===
        frame_kanan = ttk.Frame(self)
        frame_kanan.grid(row=0, column=1, sticky="nsew")
        frame_kanan.columnconfigure(0, weight=1)
        frame_kanan.rowconfigure(0, weight=1)
        frame_kanan.rowconfigure(1, weight=1)

        # Bagian Atas: Daftar Kartu
        box_kartu = ttk.LabelFrame(frame_kanan, text="Daftar Kartu dalam Deck", padding=8)
        box_kartu.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        box_kartu.columnconfigure(0, weight=1)
        box_kartu.rowconfigure(0, weight=1)

        self.__tree_kartu = ttk.Treeview(
            box_kartu,
            columns=("id", "tipe", "topik", "ef", "due", "teks"),
            show="headings",
            selectmode="browse",
            height=7,
        )
        for col, judul, lebar, rata in [
            ("id", "ID", 72, "center"),
            ("tipe", "Tipe", 95, "center"),
            ("topik", "Topik", 105, "w"),
            ("ef", "EF", 48, "center"),
            ("due", "Jatuh Tempo", 88, "center"),
            ("teks", "Pertanyaan", 240, "w"),
        ]:
            self.__tree_kartu.heading(col, text=judul)
            self.__tree_kartu.column(col, width=lebar, anchor=rata)
        self.__tree_kartu.grid(row=0, column=0, sticky="nsew")

        scroll_kartu = ttk.Scrollbar(
            box_kartu, orient="vertical", command=self.__tree_kartu.yview
        )
        self.__tree_kartu.configure(yscrollcommand=scroll_kartu.set)
        scroll_kartu.grid(row=0, column=1, sticky="ns")

        bar_kartu = ttk.Frame(box_kartu)
        bar_kartu.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        self.__lbl_info_deck = ttk.Label(bar_kartu, text="Pilih deck di panel kiri.")
        self.__lbl_info_deck.pack(side="left")
        ttk.Button(
            bar_kartu, text="Hapus Kartu Terpilih", command=self._hapus_kartu
        ).pack(side="right")

        # Bagian Bawah: Form Tambah Soal Baru
        box_form = ttk.LabelFrame(
            frame_kanan, text="Tambah Soal Baru ke Deck Terpilih", padding=8
        )
        box_form.grid(row=1, column=0, sticky="nsew")
        box_form.columnconfigure(1, weight=1)
        box_form.columnconfigure(3, weight=1)

        ttk.Label(box_form, text="Tipe Soal:").grid(row=0, column=0, sticky="w", pady=2)
        self.__var_tipe = tk.StringVar(value="Pilihan Ganda")
        combo_tipe = ttk.Combobox(
            box_form,
            textvariable=self.__var_tipe,
            values=("Pilihan Ganda", "Benar/Salah", "Esai Singkat"),
            state="readonly",
            width=18,
        )
        combo_tipe.grid(row=0, column=1, sticky="ew", padx=(4, 12), pady=2)
        combo_tipe.bind("<<ComboboxSelected>>", self._render_form_spesifik)

        ttk.Label(box_form, text="Topik:").grid(row=0, column=2, sticky="w", pady=2)
        self.__entry_topik = ttk.Entry(box_form)
        self.__entry_topik.insert(0, "Umum")
        self.__entry_topik.grid(row=0, column=3, sticky="ew", padx=(4, 0), pady=2)

        ttk.Label(box_form, text="Pertanyaan:").grid(row=1, column=0, sticky="w", pady=2)
        self.__entry_teks = ttk.Entry(box_form)
        self.__entry_teks.grid(row=1, column=1, columnspan=2, sticky="ew", padx=(4, 12), pady=2)

        frame_sulit = ttk.Frame(box_form)
        frame_sulit.grid(row=1, column=3, sticky="ew", pady=2)
        ttk.Label(frame_sulit, text="Kesulitan (1-5):").pack(side="left")
        self.__var_kesulitan = tk.IntVar(value=2)
        ttk.Spinbox(
            frame_sulit, from_=1, to=5, textvariable=self.__var_kesulitan, width=5
        ).pack(side="right")

        # Container isian dinamis sesuai tipe soal
        self.__frame_spesifik = ttk.Frame(box_form)
        self.__frame_spesifik.grid(row=2, column=0, columnspan=4, sticky="ew", pady=(6, 6))
        self.__frame_spesifik.columnconfigure(1, weight=1)
        self.__frame_spesifik.columnconfigure(3, weight=1)

        ttk.Button(
            box_form, text="Simpan Soal ke Deck", command=self._simpan_soal
        ).grid(row=3, column=0, columnspan=4, sticky="e")

        self._render_form_spesifik()

    def _render_form_spesifik(self, _event: tk.Event | None = None) -> None:
        """Menyesuaikan input form secara dinamis saat tipe soal diganti."""
        for widget in self.__frame_spesifik.winfo_children():
            widget.destroy()

        tipe = self.__var_tipe.get()
        if tipe == "Pilihan Ganda":
            self.__opsi_entries: dict[str, ttk.Entry] = {}
            for idx, label in enumerate(("A", "B", "C", "D")):
                r, c = divmod(idx, 2)
                teks_lbl = f"Opsi {label}:" if label != "D" else "Opsi D (opsional):"
                ttk.Label(self.__frame_spesifik, text=teks_lbl).grid(
                    row=r, column=c * 2, sticky="w", pady=2
                )
                ent = ttk.Entry(self.__frame_spesifik)
                ent.grid(row=r, column=c * 2 + 1, sticky="ew", padx=(4, 10), pady=2)
                self.__opsi_entries[label] = ent

            ttk.Label(self.__frame_spesifik, text="Kunci Benar:").grid(
                row=2, column=0, sticky="w", pady=2
            )
            self.__var_kunci_pg = tk.StringVar(value="A")
            ttk.Combobox(
                self.__frame_spesifik,
                textvariable=self.__var_kunci_pg,
                values=("A", "B", "C", "D"),
                state="readonly",
                width=8,
            ).grid(row=2, column=1, sticky="w", padx=(4, 0), pady=2)

        elif tipe == "Benar/Salah":
            ttk.Label(self.__frame_spesifik, text="Kunci Pernyataan:").grid(
                row=0, column=0, sticky="w", pady=4
            )
            self.__var_kunci_tf = tk.BooleanVar(value=True)
            opsi_tf = ttk.Frame(self.__frame_spesifik)
            opsi_tf.grid(row=0, column=1, sticky="w", pady=4)
            ttk.Radiobutton(
                opsi_tf, text="Benar (True)", variable=self.__var_kunci_tf, value=True
            ).pack(side="left", padx=(0, 14))
            ttk.Radiobutton(
                opsi_tf, text="Salah (False)", variable=self.__var_kunci_tf, value=False
            ).pack(side="left")

        else:
            ttk.Label(self.__frame_spesifik, text="Jawaban Acuan:").grid(
                row=0, column=0, sticky="w", pady=2
            )
            self.__entry_acuan = ttk.Entry(self.__frame_spesifik)
            self.__entry_acuan.grid(
                row=0, column=1, columnspan=3, sticky="ew", padx=(4, 0), pady=2
            )

            ttk.Label(self.__frame_spesifik, text="Kata Kunci Rubrik:").grid(
                row=1, column=0, sticky="w", pady=2
            )
            self.__entry_katakunci = ttk.Entry(self.__frame_spesifik)
            self.__entry_katakunci.grid(
                row=1, column=1, columnspan=3, sticky="ew", padx=(4, 0), pady=2
            )
            ttk.Label(
                self.__frame_spesifik,
                text="Format: kata:bobot dipisah koma (contoh: enkapsulasi:0.6, setter:0.4). Bobot default 1.0.",
                foreground="#475569",
            ).grid(row=2, column=1, columnspan=3, sticky="w")

    def refresh(self) -> None:
        """Memuat ulang daftar Deck dan Kartu dari SQLite."""
        id_sebelumnya = self.__deck_aktif.deck_id if self.__deck_aktif else None
        self.__daftar_deck = self.__repo.muat_semua_deck()

        for item in self.__tree_deck.get_children():
            self.__tree_deck.delete(item)

        for deck in self.__daftar_deck:
            due = sum(1 for k in deck if k.is_jatuh_tempo())
            self.__tree_deck.insert(
                "", "end", iid=deck.deck_id, values=(deck.nama, len(deck), due)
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
        if pilihan:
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

    def _buka_dialog_deck(self) -> None:
        dialog = tk.Toplevel(self)
        dialog.title("Buat Deck Baru")
        dialog.resizable(False, False)
        dialog.transient(self.winfo_toplevel())
        dialog.grab_set()

        frame = ttk.Frame(dialog, padding=14)
        frame.pack(fill="both", expand=True)

        ttk.Label(frame, text="Nama Deck:").grid(row=0, column=0, sticky="w", pady=4)
        ent_nama = ttk.Entry(frame, width=34)
        ent_nama.grid(row=0, column=1, pady=4, padx=(8, 0))
        ent_nama.focus_set()

        ttk.Label(frame, text="Deskripsi:").grid(row=1, column=0, sticky="w", pady=4)
        ent_desk = ttk.Entry(frame, width=34)
        ent_desk.grid(row=1, column=1, pady=4, padx=(8, 0))

        def simpan() -> None:
            try:
                deck_baru = Deck(nama=ent_nama.get(), deskripsi=ent_desk.get())
                self.__repo.simpan_deck(deck_baru)
                catat_log_aktivitas(f"GUI: Membuat deck baru '{deck_baru.nama}'.")
                self.__deck_aktif = deck_baru
                dialog.destroy()
                self.__on_data_changed()
            except (BagBugBagError, ValueError) as err:
                messagebox.showerror("Gagal Membuat Deck", str(err), parent=dialog)

        bar = ttk.Frame(frame)
        bar.grid(row=2, column=0, columnspan=2, sticky="e", pady=(10, 0))
        ttk.Button(bar, text="Batal", command=dialog.destroy).pack(side="left", padx=(0, 6))
        ttk.Button(bar, text="Simpan", command=simpan).pack(side="left")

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

        tipe = self.__var_tipe.get()
        teks = self.__entry_teks.get()
        topik = self.__entry_topik.get().strip() or "Umum"

        try:
            kesulitan = int(self.__var_kesulitan.get())
            if tipe == "Pilihan Ganda":
                opsi = {
                    label: ent.get().strip()
                    for label, ent in self.__opsi_entries.items()
                    if ent.get().strip()
                }
                soal = MultipleChoice(
                    teks=teks,
                    opsi=opsi,
                    kunci_jawaban=self.__var_kunci_pg.get(),
                    topik=topik,
                    tingkat_kesulitan=kesulitan,
                )
            elif tipe == "Benar/Salah":
                soal = TrueFalse(
                    teks=teks,
                    kunci_jawaban=bool(self.__var_kunci_tf.get()),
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
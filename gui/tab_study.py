from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from datetime import date, timedelta
from tkinter import messagebox, ttk

from grader import CombinedGrader, Grader, KeywordGrader, TfidfGrader
from models import Card, Deck, MultipleChoice, ShortEssay, TrueFalse
from scheduler import CramScheduler, SM2Scheduler, Scheduler
from services import StudySession
from storage import Repository
from utils import catat_log_aktivitas
from utils.exceptions import BagBugBagError, DeckKosongError


class TabStudy(ttk.Frame):
    """Tab sesi latihan adaptif (SM-2/Cram Mode) dan penilai esai otomatis."""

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
        self.__sesi: StudySession | None = None
        self.__kartu_aktif: Card | None = None
        self.__total_antrean_awal: int = 0
        self.__indeks_kartu: int = 0

        self.__var_jawaban_pilihan = tk.StringVar()
        self.__txt_esai: tk.Text | None = None

        self._bangun_ui()
        self.refresh()

    def _bangun_ui(self) -> None:
        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        # === 1. BAR PENGATURAN SESI ===
        box_cfg = ttk.LabelFrame(self, text="Pengaturan Sesi Belajar", padding=8)
        box_cfg.grid(row=0, column=0, sticky="ew", pady=(0, 8))
        box_cfg.columnconfigure(1, weight=1)

        ttk.Label(box_cfg, text="Deck:").grid(row=0, column=0, sticky="w", padx=(0, 6))
        self.__var_deck = tk.StringVar()
        self.__combo_deck = ttk.Combobox(
            box_cfg, textvariable=self.__var_deck, state="readonly", width=34
        )
        self.__combo_deck.grid(row=0, column=1, sticky="ew", padx=(0, 12))

        ttk.Label(box_cfg, text="Jadwal:").grid(row=0, column=2, sticky="w", padx=(0, 6))
        self.__var_mode = tk.StringVar(value="SM-2 Standar")
        combo_mode = ttk.Combobox(
            box_cfg,
            textvariable=self.__var_mode,
            values=("SM-2 Standar", "Cram Mode"),
            state="readonly",
            width=15,
        )
        combo_mode.grid(row=0, column=3, padx=(0, 10))
        combo_mode.bind("<<ComboboxSelected>>", self._toggle_tanggal_ujian)

        ttk.Label(box_cfg, text="Tgl Ujian:").grid(row=0, column=4, sticky="w", padx=(0, 4))
        self.__entry_tgl_ujian = ttk.Entry(box_cfg, width=12)
        self.__entry_tgl_ujian.insert(0, (date.today() + timedelta(days=7)).isoformat())
        self.__entry_tgl_ujian.configure(state="disabled")
        self.__entry_tgl_ujian.grid(row=0, column=5, padx=(0, 12))

        ttk.Label(box_cfg, text="Penilai Esai:").grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.__var_grader = tk.StringVar(value="Combined (Rubrik + TF-IDF)")
        ttk.Combobox(
            box_cfg,
            textvariable=self.__var_grader,
            values=(
                "Combined (Rubrik + TF-IDF)",
                "Keyword Only",
                "TF-IDF Only",
            ),
            state="readonly",
            width=28,
        ).grid(row=1, column=1, sticky="w", pady=(6, 0))

        bar_aksi_sesi = ttk.Frame(box_cfg)
        bar_aksi_sesi.grid(row=1, column=2, columnspan=4, sticky="e", pady=(6, 0))
        self.__btn_mulai = ttk.Button(
            bar_aksi_sesi, text="Mulai Sesi Belajar", command=self._mulai_sesi
        )
        self.__btn_mulai.pack(side="left", padx=(0, 6))
        self.__btn_akhiri = ttk.Button(
            bar_aksi_sesi,
            text="Akhiri Sesi",
            command=self._akhiri_sesi,
            state="disabled",
        )
        self.__btn_akhiri.pack(side="left")

        # === 2. PROGRES SESI ===
        bar_prog = ttk.Frame(self)
        bar_prog.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        bar_prog.columnconfigure(1, weight=1)

        self.__lbl_progres = ttk.Label(
            bar_prog,
            text="Belum ada sesi aktif. Pilih Deck lalu klik 'Mulai Sesi Belajar'.",
        )
        self.__lbl_progres.grid(row=0, column=0, sticky="w", padx=(0, 12))
        self.__progress_bar = ttk.Progressbar(bar_prog, mode="determinate", maximum=100)
        self.__progress_bar.grid(row=0, column=1, sticky="ew")

        # === 3. AREA PERTANYAAN & INPUT ===
        box_soal = ttk.LabelFrame(self, text="Kartu Aktif", padding=12)
        box_soal.grid(row=2, column=0, sticky="nsew", pady=(0, 8))
        box_soal.columnconfigure(0, weight=1)
        box_soal.rowconfigure(2, weight=1)

        self.__lbl_meta = ttk.Label(box_soal, text="-", foreground="#475569")
        self.__lbl_meta.grid(row=0, column=0, sticky="w")

        self.__lbl_teks_soal = ttk.Label(
            box_soal,
            text="Soal akan ditampilkan di sini setelah sesi dimulai.",
            font=("Segoe UI", 12, "bold"),
            wraplength=880,
            justify="left",
        )
        self.__lbl_teks_soal.grid(row=1, column=0, sticky="w", pady=(6, 10))

        self.__frame_input = ttk.Frame(box_soal)
        self.__frame_input.grid(row=2, column=0, sticky="nsew")
        self.__frame_input.columnconfigure(0, weight=1)

        bar_jawab = ttk.Frame(box_soal)
        bar_jawab.grid(row=3, column=0, sticky="ew", pady=(10, 0))
        self.__btn_kirim = ttk.Button(
            bar_jawab, text="Kirim Jawaban", command=self._kirim_jawaban, state="disabled"
        )
        self.__btn_kirim.pack(side="left", padx=(0, 8))
        self.__btn_lanjut = ttk.Button(
            bar_jawab,
            text="Soal Berikutnya →",
            command=self._muat_kartu_berikutnya,
            state="disabled",
        )
        self.__btn_lanjut.pack(side="left")

        # === 4. PANEL UMPAN BALIK ===
        box_fb = ttk.LabelFrame(self, text="Hasil Evaluasi & Umpan Balik Konsep", padding=10)
        box_fb.grid(row=3, column=0, sticky="ew")
        box_fb.columnconfigure(0, weight=1)

        self.__lbl_skor = ttk.Label(
            box_fb,
            text="Skor: - | Kualitas SM-2: - | Jadwal Ulang: -",
            font=("Segoe UI", 10, "bold"),
        )
        self.__lbl_skor.grid(row=0, column=0, sticky="w")

        self.__lbl_tercakup = ttk.Label(box_fb, text="Konsep tercakup: -", foreground="#187A52")
        self.__lbl_tercakup.grid(row=1, column=0, sticky="w", pady=(4, 0))

        self.__lbl_hilang = ttk.Label(box_fb, text="Konsep belum disebut: -", foreground="#B93838")
        self.__lbl_hilang.grid(row=2, column=0, sticky="w", pady=(2, 0))

        self.__lbl_umpan_balik = ttk.Label(
            box_fb, text="Umpan balik: -", wraplength=880, justify="left"
        )
        self.__lbl_umpan_balik.grid(row=3, column=0, sticky="w", pady=(4, 0))

    def _toggle_tanggal_ujian(self, _event: tk.Event | None = None) -> None:
        if self.__var_mode.get() == "Cram Mode":
            self.__entry_tgl_ujian.configure(state="normal")
        else:
            self.__entry_tgl_ujian.configure(state="disabled")

    def refresh(self) -> None:
        """Memperbarui pilihan Deck pada dropdown (menjaga pilihan saat ini)."""
        pilihan_lama = self.__var_deck.get()
        self.__daftar_deck = self.__repo.muat_semua_deck()
        label_list = [
            f"{d.nama} ({sum(1 for k in d if k.is_jatuh_tempo())}/{len(d)} due)"
            for d in self.__daftar_deck
        ]
        self.__combo_deck.configure(values=label_list)
        if not label_list:
            self.__var_deck.set("")
            return
        if pilihan_lama in label_list:
            self.__var_deck.set(pilihan_lama)
        elif not self.__sesi or not self.__sesi.is_aktif:
            self.__var_deck.set(label_list[0])

    def _buat_scheduler(self) -> Scheduler:
        if self.__var_mode.get() == "Cram Mode":
            tgl_str = self.__entry_tgl_ujian.get().strip()
            try:
                tgl_ujian = date.fromisoformat(tgl_str)
            except ValueError as err:
                raise ValueError(
                    "Format tanggal ujian harus YYYY-MM-DD (contoh: 2026-12-20)."
                ) from err
            return CramScheduler(tanggal_ujian=tgl_ujian, target_tinjauan=3)
        return SM2Scheduler()

    def _buat_grader(self, deck: Deck) -> Grader:
        korpus = [
            k.question.rubrik.jawaban_acuan
            for k in deck
            if isinstance(k.question, ShortEssay)
        ]
        pilihan = self.__var_grader.get()
        if pilihan == "Keyword Only":
            return KeywordGrader()
        if pilihan == "TF-IDF Only":
            return TfidfGrader(korpus_dek=korpus)
        return CombinedGrader(
            bobot_kata_kunci=0.6,
            bobot_tfidf=0.4,
            tfidf_grader=TfidfGrader(korpus_dek=korpus),
        )

    def _mulai_sesi(self) -> None:
        idx = self.__combo_deck.current()
        if idx < 0 or idx >= len(self.__daftar_deck):
            messagebox.showwarning("Peringatan", "Pilih Deck terlebih dahulu.")
            return

        deck = self.__repo.muat_deck(self.__daftar_deck[idx].deck_id)
        if deck is None:
            messagebox.showerror("Error", "Deck tidak ditemukan di database.")
            return

        try:
            scheduler = self._buat_scheduler()
            grader = self._buat_grader(deck)
            self.__sesi = StudySession(deck=deck, scheduler=scheduler, grader=grader)
            antrean = self.__sesi.mulai()
        except DeckKosongError as err:
            messagebox.showwarning("Deck Kosong", str(err))
            return
        except (BagBugBagError, ValueError) as err:
            messagebox.showerror("Gagal Memulai Sesi", str(err))
            return

        if not antrean:
            messagebox.showinfo(
                "Semua Terjadwal",
                f"Tidak ada kartu yang jatuh tempo hari ini pada deck '{deck.nama}'.",
            )
            self.__sesi = None
            return

        self.__total_antrean_awal = len(antrean)
        self.__indeks_kartu = 0
        self.__btn_akhiri.configure(state="normal")
        self._reset_panel_umpan_balik()
        self._muat_kartu_berikutnya()

    def _muat_kartu_berikutnya(self) -> None:
        if self.__sesi is None:
            return

        kartu = self.__sesi.kartu_berikutnya()
        if kartu is None:
            self._akhiri_sesi()
            return

        self.__kartu_aktif = kartu
        self.__indeks_kartu += 1
        persen = ((self.__indeks_kartu - 1) / max(1, self.__total_antrean_awal)) * 100
        self.__progress_bar["value"] = persen
        self.__lbl_progres.configure(
            text=(
                f"Kartu {self.__indeks_kartu} dari {self.__total_antrean_awal} | "
                f"ID: {kartu.card_id} | EF: {kartu.ease_factor:.2f} | "
                f"Rasio Salah: {kartu.tingkat_kesalahan * 100:.0f}%"
            )
        )

        soal = kartu.question
        self.__lbl_meta.configure(
            text=(
                f"Tipe: {soal.tipe().upper()}  •  Topik: {soal.topik}  •  "
                f"Kesulitan: {soal.tingkat_kesulitan}/5"
            )
        )
        self.__lbl_teks_soal.configure(text=soal.teks)

        self._render_input_soal(soal)
        self._reset_panel_umpan_balik()
        self.__btn_kirim.configure(state="normal")
        self.__btn_lanjut.configure(state="disabled")

    def _render_input_soal(self, soal: object) -> None:
        for widget in self.__frame_input.winfo_children():
            widget.destroy()

        self.__txt_esai = None
        self.__var_jawaban_pilihan.set("")

        if isinstance(soal, MultipleChoice):
            for label, isi in soal.opsi.items():
                ttk.Radiobutton(
                    self.__frame_input,
                    text=f"{label}. {isi}",
                    variable=self.__var_jawaban_pilihan,
                    value=label,
                ).pack(anchor="w", pady=3)
        elif isinstance(soal, TrueFalse):
            for teks_opsi in ("Benar", "Salah"):
                ttk.Radiobutton(
                    self.__frame_input,
                    text=teks_opsi,
                    variable=self.__var_jawaban_pilihan,
                    value=teks_opsi,
                ).pack(anchor="w", pady=3)
        elif isinstance(soal, ShortEssay):
            ttk.Label(
                self.__frame_input,
                text="Tulis jawaban esai singkat Anda di bawah ini:",
            ).pack(anchor="w", pady=(0, 4))
            self.__txt_esai = tk.Text(
                self.__frame_input, height=5, wrap="word", font=("Segoe UI", 10)
            )
            self.__txt_esai.pack(fill="both", expand=True)
            self.__txt_esai.focus_set()

    def _ambil_jawaban_input(self) -> str:
        if self.__txt_esai is not None:
            return self.__txt_esai.get("1.0", "end").strip()
        return self.__var_jawaban_pilihan.get().strip()

    def _kirim_jawaban(self) -> None:
        if self.__sesi is None or self.__kartu_aktif is None:
            return

        jawaban = self._ambil_jawaban_input()
        try:
            hasil, log = self.__sesi.jawab(jawaban)
            self.__repo.simpan_kartu(self.__sesi.deck.deck_id, self.__kartu_aktif)
            self.__repo.simpan_review_log(self.__sesi.deck.deck_id, log)
        except BagBugBagError as err:
            # Kartu tetap aktif di antrean bila input tidak valid
            messagebox.showwarning("Jawaban Tidak Valid", str(err))
            return

        status = "BENAR" if hasil.benar else "PERLU PENGULANGAN"
        self.__lbl_skor.configure(
            text=(
                f"Status: {status} | Skor: {hasil.skor:.1f}/100 | "
                f"Kualitas SM-2: {log.kualitas}/5 | "
                f"Jadwal Ulang: {log.interval_baru} hari "
                f"(Due: {self.__kartu_aktif.due_date.isoformat()}, EF: {log.ease_factor_baru:.2f})"
            )
        )
        tercakup = ", ".join(hasil.konsep_tercakup) if hasil.konsep_tercakup else "-"
        hilang = ", ".join(hasil.konsep_hilang) if hasil.konsep_hilang else "Tidak ada"
        self.__lbl_tercakup.configure(text=f"Konsep tercakup: {tercakup}")
        self.__lbl_hilang.configure(text=f"Konsep belum disebut: {hilang}")
        self.__lbl_umpan_balik.configure(text=f"Umpan balik: {hasil.umpan_balik}")

        self.__progress_bar["value"] = (
            self.__indeks_kartu / max(1, self.__total_antrean_awal)
        ) * 100
        self.__btn_kirim.configure(state="disabled")
        self.__btn_lanjut.configure(
            state="normal",
            text="Soal Berikutnya →"
            if self.__sesi.kartu_berikutnya() is not None
            else "Lihat Rekap Sesi ✓",
        )
        self.__on_data_changed()

    def _akhiri_sesi(self) -> None:
        if self.__sesi is None:
            return

        rekap = self.__sesi.selesai()
        catat_log_aktivitas(
            f"GUI: Sesi '{rekap['nama_deck']}' selesai — "
            f"{rekap['total_dijawab']} soal, akurasi {rekap['akurasi']}%."
        )
        messagebox.showinfo(
            "Rekap Sesi Belajar",
            (
                f"Deck: {rekap['nama_deck']}\n"
                f"Total Dijawab: {rekap['total_dijawab']}\n"
                f"Total Benar: {rekap['total_benar']}\n"
                f"Akurasi: {rekap['akurasi']}%\n"
                f"Rata-rata Skor: {rekap['rata_rata_skor']}"
            ),
        )
        self.__sesi = None
        self.__kartu_aktif = None
        self.__btn_kirim.configure(state="disabled")
        self.__btn_lanjut.configure(state="disabled", text="Soal Berikutnya →")
        self.__btn_akhiri.configure(state="disabled")
        self.__lbl_progres.configure(text="Sesi selesai. Pilih Deck untuk memulai sesi baru.")
        self.__on_data_changed()

    def _reset_panel_umpan_balik(self) -> None:
        self.__lbl_skor.configure(text="Skor: - | Kualitas SM-2: - | Jadwal Ulang: -")
        self.__lbl_tercakup.configure(text="Konsep tercakup: -")
        self.__lbl_hilang.configure(text="Konsep belum disebut: -")
        self.__lbl_umpan_balik.configure(text="Umpan balik: -")
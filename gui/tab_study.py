from __future__ import annotations

import time
import tkinter as tk
from collections.abc import Callable
from tkinter import messagebox

import customtkinter as ctk

from gui import tema
from gui.opsi_latihan import OpsiLatihan
from models import Card, Deck, HasilJawaban, MultipleChoice, Question, ReviewLog, ShortEssay, TrueFalse
from services import StudySession
from storage import Repository
from utils import catat_log_aktivitas
from utils.exceptions import BagBugBagError


class TabStudy(ctk.CTkFrame):
    """Halaman kuis: satu soal per layar, timer, skor, dan umpan balik langsung."""

    LEBAR_KONTEN = 860

    def __init__(
        self,
        parent: tk.Misc,
        repository: Repository,
        on_data_changed: Callable[[], None],
        on_selesai: Callable[[], None] | None = None,
    ) -> None:
        super().__init__(parent, fg_color=tema.LATAR, corner_radius=0)
        self.__repo = repository
        self.__on_data_changed = on_data_changed
        self.__on_selesai = on_selesai or (lambda: None)

        self.__deck: Deck | None = None
        self.__opsi = OpsiLatihan()
        self.__sesi: StudySession | None = None
        self.__kartu_aktif: Card | None = None
        self.__sudah_dijawab = False
        self.__rekam_soal: list[tuple[Question, HasilJawaban]] = []

        self.__id_timer: str | None = None
        self.__sisa_detik = 0
        self.__waktu_mulai = 0.0
        self.__ikatan_tombol: list[tuple[str, str]] = []

        self.__tombol_opsi: dict[str, ctk.CTkButton] = {}
        self.__txt_esai: ctk.CTkTextbox | None = None

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)
        self._bangun_bar_atas()
        self.__badan = ctk.CTkScrollableFrame(self, fg_color=tema.LATAR, corner_radius=0)
        self.__badan.grid(row=1, column=0, sticky="nsew")
        # kolom tengah selebar LEBAR_KONTEN, kiri-kanan mengisi sisa ruang
        self.__badan.columnconfigure((0, 2), weight=1)
        self.__badan.columnconfigure(1, minsize=self.LEBAR_KONTEN)

    # ------------------------------------------------------------------ kerangka

    def _bangun_bar_atas(self) -> None:
        bar = ctk.CTkFrame(self, fg_color=tema.KARTU, corner_radius=0, height=72)
        bar.grid(row=0, column=0, sticky="ew")
        bar.grid_propagate(False)
        bar.columnconfigure(2, weight=1)
        bar.rowconfigure(0, weight=1)

        tema.tombol(bar, "Keluar", self._konfirmasi_keluar, "sekunder", nama_ikon="x", width=100).grid(
            row=0, column=0, padx=(22, 16)
        )
        judul = ctk.CTkFrame(bar, fg_color="transparent")
        judul.grid(row=0, column=1, sticky="w")
        self.__lbl_deck = ctk.CTkLabel(judul, text="", font=tema.font(15, True), text_color=tema.TEKS, anchor="w")
        self.__lbl_deck.pack(anchor="w")
        self.__lbl_mode = ctk.CTkLabel(judul, text="", font=tema.font(12), text_color=tema.REDUP, anchor="w")
        self.__lbl_mode.pack(anchor="w")

        tengah = ctk.CTkFrame(bar, fg_color="transparent")
        tengah.grid(row=0, column=2, sticky="ew", padx=28)
        tengah.columnconfigure(0, weight=1)
        self.__lbl_nomor = ctk.CTkLabel(tengah, text="", font=tema.font(12, True), text_color=tema.REDUP)
        self.__lbl_nomor.grid(row=0, column=0, sticky="w")
        self.__bar_progres = ctk.CTkProgressBar(tengah, height=10, progress_color=tema.EMAS, fg_color="#E2E8F0")
        self.__bar_progres.set(0)
        self.__bar_progres.grid(row=1, column=0, sticky="ew", pady=(2, 0))

        self.__lbl_timer = tema.lencana(bar, "00:00", tema.NAVY, tema.NAVY_MUDA, "clock")
        self.__lbl_timer.configure(font=tema.font(14, True), height=34)
        self.__lbl_timer.grid(row=0, column=3, padx=(0, 10))
        self.__lbl_skor = tema.lencana(bar, "0 benar", tema.HIJAU, tema.HIJAU_MUDA, "trophy")
        self.__lbl_skor.configure(font=tema.font(14, True), height=34)
        self.__lbl_skor.grid(row=0, column=4, padx=(0, 22))

    def _kosongkan_badan(self) -> ctk.CTkFrame:
        for widget in self.__badan.winfo_children():
            widget.destroy()
        self.__tombol_opsi = {}
        self.__txt_esai = None
        konten = ctk.CTkFrame(self.__badan, fg_color="transparent")
        konten.grid(row=0, column=1, sticky="ew", pady=26)
        return konten

    # ------------------------------------------------------------------ alur sesi

    def mulai(self, deck: Deck, opsi: OpsiLatihan) -> None:
        self.__deck = deck
        self.__opsi = opsi
        self.__rekam_soal = []
        self.__lbl_deck.configure(text=deck.nama)
        teks_waktu = (
            f"{opsi.batas_waktu_detik} detik per soal" if opsi.batas_waktu_detik else "tanpa batas waktu"
        )
        self.__lbl_mode.configure(text=f"{deck.mata_kuliah}  ·  {opsi.mode}  ·  {teks_waktu}")

        try:
            self.__sesi = StudySession(
                deck=deck,
                scheduler=opsi.buat_scheduler(),
                grader=opsi.buat_grader(deck),
                acak=opsi.acak,
                semua_kartu=opsi.semua_kartu,
            )
            antrean = self.__sesi.mulai()
        except (BagBugBagError, ValueError) as err:
            self._tampilkan_kosong(str(err))
            return

        if not antrean:
            self._tampilkan_kosong(
                "Tidak ada kartu yang jatuh tempo hari ini. Coba mode Latihan Acak untuk berlatih bebas."
            )
            return

        self.__waktu_mulai = time.monotonic()
        self._pasang_tombol_keyboard()
        self._tampilkan_soal()

    def _tampilkan_kosong(self, pesan: str) -> None:
        konten = self._kosongkan_badan()
        kartu = tema.kartu(konten, width=self.LEBAR_KONTEN)
        kartu.pack(fill="x")
        ctk.CTkLabel(
            kartu, text="", image=tema.ikon("calendar-event", tema.NAVY, 34),
            fg_color=tema.NAVY_MUDA, corner_radius=20, width=72, height=72,
        ).pack(pady=(36, 12))
        ctk.CTkLabel(kartu, text="Belum ada soal untuk sesi ini", font=tema.font(18, True), text_color=tema.TEKS).pack()
        ctk.CTkLabel(
            kartu, text=pesan, font=tema.font(13), text_color=tema.REDUP, wraplength=600
        ).pack(pady=(4, 20))
        tema.tombol(kartu, "Kembali", self.__on_selesai, "utama", nama_ikon="arrow-left", width=150).pack(pady=(0, 32))

    def _tampilkan_soal(self) -> None:
        assert self.__sesi is not None
        kartu_soal = self.__sesi.kartu_berikutnya()
        if kartu_soal is None:
            self._tampilkan_rekap()
            return

        self.__kartu_aktif = kartu_soal
        self.__sudah_dijawab = False
        soal = kartu_soal.question
        nomor, total = self.__sesi.nomor_soal, self.__sesi.total_soal
        self.__lbl_nomor.configure(text=f"Soal {nomor} dari {total}")
        self.__bar_progres.set((nomor - 1) / total)

        konten = self._kosongkan_badan()
        kartu = tema.kartu(konten, width=self.LEBAR_KONTEN)
        kartu.pack(fill="x")

        lencana = ctk.CTkFrame(kartu, fg_color="transparent")
        lencana.pack(fill="x", padx=32, pady=(28, 0))
        nama_tipe = {"multiple_choice": "Pilihan Ganda", "true_false": "Benar / Salah", "short_essay": "Esai Singkat"}
        tema.lencana(lencana, nama_tipe.get(soal.tipe(), soal.tipe()), tema.NAVY, tema.NAVY_MUDA).pack(side="left")
        tema.lencana(lencana, soal.topik, "#7C3AED", "#F1EAFE").pack(side="left", padx=6)
        tema.lencana(lencana, "Kesulitan " + "●" * soal.tingkat_kesulitan + "○" * (5 - soal.tingkat_kesulitan),
                     "#B7791F", tema.EMAS_MUDA).pack(side="left")

        ctk.CTkLabel(
            kartu, text=soal.teks, font=tema.font(21, True), text_color=tema.TEKS,
            wraplength=self.LEBAR_KONTEN - 70, justify="left", anchor="w",
        ).pack(fill="x", padx=32, pady=(18, 18))

        self.__area_jawab = ctk.CTkFrame(kartu, fg_color="transparent")
        self.__area_jawab.pack(fill="x", padx=32, pady=(0, 10))
        self._render_input(soal)

        self.__area_umpan = ctk.CTkFrame(kartu, fg_color="transparent")
        self.__area_umpan.pack(fill="x", padx=32, pady=(0, 28))

        self._mulai_timer()

    def _render_input(self, soal: Question) -> None:
        if isinstance(soal, MultipleChoice):
            for label, isi in soal.opsi.items():
                btn = ctk.CTkButton(
                    self.__area_jawab,
                    text=f"   {label}.   {isi}",
                    anchor="w",
                    height=54,
                    corner_radius=12,
                    border_width=2,
                    border_color=tema.GARIS,
                    fg_color=tema.KARTU,
                    hover_color=tema.NAVY_MUDA,
                    text_color=tema.TEKS,
                    text_color_disabled=tema.TEKS,
                    font=tema.font(15),
                    command=lambda l=label: self._kirim(l),
                )
                btn.pack(fill="x", pady=5)
                self.__tombol_opsi[label] = btn
            tema.label(self.__area_jawab, "Klik jawaban atau tekan huruf A-D di keyboard.", True,
                       font=tema.font(12)).pack(anchor="w", pady=(4, 0))
        elif isinstance(soal, TrueFalse):
            baris = ctk.CTkFrame(self.__area_jawab, fg_color="transparent")
            baris.pack(fill="x")
            baris.columnconfigure((0, 1), weight=1, uniform="tf")
            for kolom, (teks, nama_ikon) in enumerate((("Benar", "check"), ("Salah", "x"))):
                btn = ctk.CTkButton(
                    baris, text=f"  {teks}", image=tema.ikon(nama_ikon, tema.NAVY, 24), compound="left",
                    height=72, corner_radius=12, border_width=2, border_color=tema.GARIS,
                    fg_color=tema.KARTU, hover_color=tema.NAVY_MUDA, text_color=tema.TEKS,
                    text_color_disabled=tema.TEKS, font=tema.font(17, True),
                    command=lambda t=teks: self._kirim(t),
                )
                btn.grid(row=0, column=kolom, sticky="ew", padx=(0 if kolom == 0 else 6, 6 if kolom == 0 else 0))
                self.__tombol_opsi[teks] = btn
            tema.label(
                self.__area_jawab,
                "Klik jawaban atau tekan huruf B (Benar) / S (Salah) di keyboard.",
                True,
                font=tema.font(12),
            ).pack(anchor="w", pady=(6, 0))
        elif isinstance(soal, ShortEssay):
            self.__txt_esai = ctk.CTkTextbox(
                self.__area_jawab, height=140, wrap="word", corner_radius=12, border_width=2,
                border_color=tema.GARIS, fg_color="#FFFFFF", text_color=tema.TEKS, font=tema.font(15),
            )
            self.__txt_esai.pack(fill="x")
            self.__txt_esai.focus_set()
            bawah = ctk.CTkFrame(self.__area_jawab, fg_color="transparent")
            bawah.pack(fill="x", pady=(10, 0))
            tema.label(bawah, "Tulis dengan kalimatmu sendiri. Ctrl+Enter untuk mengirim.", True,
                       font=tema.font(12)).pack(side="left")
            self.__btn_kirim_esai = tema.tombol(
                bawah, "Kirim Jawaban", lambda: self._kirim(None), "utama", nama_ikon="check", width=170, height=42
            )
            self.__btn_kirim_esai.pack(side="right")

    def _kirim(self, jawaban: str | None) -> None:
        if self.__sesi is None or self.__kartu_aktif is None or self.__sudah_dijawab:
            return
        if jawaban is None and self.__txt_esai is not None:
            jawaban = self.__txt_esai.get("1.0", "end").strip()
        try:
            hasil, log = self.__sesi.jawab(jawaban or "")
        except BagBugBagError as err:
            # jawaban tidak valid (mis. esai kosong): kartu tetap aktif dan timer berjalan
            self._tampilkan_peringatan(str(err))
            return
        self._setelah_dinilai(hasil, log, jawaban)

    def _waktu_habis(self) -> None:
        if self.__sesi is None or self.__sudah_dijawab:
            return
        hasil, log = self.__sesi.waktu_habis()
        self._setelah_dinilai(hasil, log, None)

    def _setelah_dinilai(self, hasil: HasilJawaban, log: ReviewLog, jawaban: str | None) -> None:
        assert self.__sesi is not None and self.__kartu_aktif is not None and self.__deck is not None
        self.__sudah_dijawab = True
        self._hentikan_timer()
        kartu = self.__kartu_aktif
        try:
            self.__repo.simpan_kartu(self.__deck.deck_id, kartu)
            self.__repo.simpan_review_log(self.__deck.deck_id, log)
        except BagBugBagError as err:
            messagebox.showerror("Gagal Menyimpan", str(err))
        self.__rekam_soal.append((kartu.question, hasil))
        self.__on_data_changed()

        benar = sum(1 for _, h in self.__rekam_soal if h.benar)
        self.__lbl_skor.configure(text=f" {benar} benar")
        self.__bar_progres.set(len(self.__rekam_soal) / self.__sesi.total_soal)
        self._warnai_pilihan(kartu.question, jawaban)
        self._tampilkan_umpan_balik(kartu, hasil, log)

    def _warnai_pilihan(self, soal: Question, jawaban: str | None) -> None:
        if isinstance(soal, MultipleChoice):
            kunci = soal.kunci_jawaban
        elif isinstance(soal, TrueFalse):
            kunci = "Benar" if soal.kunci_jawaban else "Salah"
        else:
            if self.__txt_esai is not None:
                self.__txt_esai.configure(state="disabled")
                self.__btn_kirim_esai.configure(state="disabled")
            return
        for label, btn in self.__tombol_opsi.items():
            if label == kunci:
                btn.configure(fg_color=tema.HIJAU_MUDA, border_color=tema.HIJAU)
            elif label == jawaban:
                btn.configure(fg_color=tema.MERAH_MUDA, border_color=tema.MERAH)
            btn.configure(state="disabled")

    def _tampilkan_umpan_balik(self, kartu: Card, hasil: HasilJawaban, log: ReviewLog) -> None:
        for widget in self.__area_umpan.winfo_children():
            widget.destroy()
        soal = kartu.question
        warna, latar, nama_ikon = (
            (tema.HIJAU, tema.HIJAU_MUDA, "check") if hasil.benar else (tema.MERAH, tema.MERAH_MUDA, "x")
        )
        if log.kualitas == 0 and hasil.skor == 0 and "Waktu habis" in hasil.umpan_balik:
            judul = "Waktu habis!"
        else:
            judul = "Jawaban kamu benar!" if hasil.benar else "Jawaban kamu belum tepat"

        panel = ctk.CTkFrame(self.__area_umpan, fg_color=latar, corner_radius=12, border_width=1, border_color=warna)
        panel.pack(fill="x", pady=(8, 0))
        atas = ctk.CTkFrame(panel, fg_color="transparent")
        atas.pack(fill="x", padx=18, pady=(14, 4))
        ctk.CTkLabel(
            atas, text="", image=tema.ikon(nama_ikon, "#FFFFFF", 20), fg_color=warna,
            corner_radius=16, width=32, height=32,
        ).pack(side="left")
        ctk.CTkLabel(atas, text=judul, font=tema.font(17, True), text_color=warna).pack(side="left", padx=10)
        ctk.CTkLabel(atas, text=f"Skor {hasil.skor:.0f}/100", font=tema.font(15, True), text_color=warna).pack(side="right")

        baris_detail: list[str] = []
        if isinstance(soal, MultipleChoice) and not hasil.benar:
            baris_detail.append(f"Jawaban yang benar: {soal.kunci_jawaban}. {soal.opsi[soal.kunci_jawaban]}")
        elif isinstance(soal, TrueFalse) and not hasil.benar:
            baris_detail.append(f"Pernyataan ini {'BENAR' if soal.kunci_jawaban else 'SALAH'}.")
        elif isinstance(soal, ShortEssay):
            if hasil.konsep_tercakup:
                baris_detail.append("Konsep yang sudah kamu sebut: " + ", ".join(hasil.konsep_tercakup))
            if hasil.konsep_hilang:
                baris_detail.append("Konsep yang belum disebut: " + ", ".join(hasil.konsep_hilang))
            baris_detail.append("Contoh jawaban: " + soal.rubrik.jawaban_acuan)
        if hasil.umpan_balik and not isinstance(soal, (MultipleChoice, TrueFalse)):
            baris_detail.append(hasil.umpan_balik)
        elif "Waktu habis" in hasil.umpan_balik:
            baris_detail.append(hasil.umpan_balik)

        for teks in baris_detail:
            ctk.CTkLabel(
                panel, text=teks, font=tema.font(14), text_color=tema.TEKS, anchor="w",
                justify="left", wraplength=self.LEBAR_KONTEN - 120,
            ).pack(fill="x", padx=60, pady=1)

        hari = log.interval_baru
        jadwal = "besok" if hari == 1 else f"{hari} hari lagi"
        ctk.CTkLabel(
            panel, text=f"Rekomendasi: kartu ini akan muncul lagi {jadwal} ({kartu.due_date.strftime('%d-%m-%Y')}).",
            font=tema.font(13), text_color=tema.REDUP, anchor="w",
        ).pack(fill="x", padx=60, pady=(4, 14))

        terakhir = self.__sesi is not None and self.__sesi.kartu_berikutnya() is None
        tema.tombol(
            self.__area_umpan,
            "Lihat Hasil" if terakhir else "Soal Berikutnya",
            self._tampilkan_soal,
            "utama",
            nama_ikon="trophy" if terakhir else "player-play",
            width=200,
            height=44,
        ).pack(anchor="e", pady=(14, 0))
        self.after(50, self._gulir_ke_bawah)

    def _gulir_ke_bawah(self) -> None:
        canvas = getattr(self.__badan, "_parent_canvas", None)
        if canvas is not None:
            try:
                canvas.yview_moveto(1.0)
            except tk.TclError:
                pass

    def _tampilkan_peringatan(self, pesan: str) -> None:
        for widget in self.__area_umpan.winfo_children():
            widget.destroy()
        ctk.CTkLabel(
            self.__area_umpan, text=pesan, font=tema.font(12, True), text_color=tema.MERAH, anchor="w",
        ).pack(fill="x", pady=(6, 0))

    # ------------------------------------------------------------------ timer

    def _mulai_timer(self) -> None:
        self._hentikan_timer()
        self.__sisa_detik = self.__opsi.batas_waktu_detik
        self._detak()

    def _detak(self) -> None:
        if self.__opsi.batas_waktu_detik:
            menit, detik = divmod(max(self.__sisa_detik, 0), 60)
            kritis = self.__sisa_detik <= 10
            self.__lbl_timer.configure(
                text=f" {menit:02d}:{detik:02d}",
                text_color=tema.MERAH if kritis else tema.NAVY,
                fg_color=tema.MERAH_MUDA if kritis else tema.NAVY_MUDA,
                image=tema.ikon("clock", tema.MERAH if kritis else tema.NAVY, 14),
            )
            if self.__sisa_detik <= 0:
                self.__id_timer = None
                self._waktu_habis()
                return
            self.__sisa_detik -= 1
        else:
            menit, detik = divmod(int(time.monotonic() - self.__waktu_mulai), 60)
            self.__lbl_timer.configure(text=f" {menit:02d}:{detik:02d}")
        self.__id_timer = self.after(1000, self._detak)

    def _hentikan_timer(self) -> None:
        if self.__id_timer is not None:
            self.after_cancel(self.__id_timer)
            self.__id_timer = None

    # ------------------------------------------------------------------ rekap

    def _tampilkan_rekap(self) -> None:
        assert self.__sesi is not None and self.__deck is not None
        self._hentikan_timer()
        self._lepas_tombol_keyboard()
        rekap = self.__sesi.selesai()
        durasi = int(time.monotonic() - self.__waktu_mulai)
        catat_log_aktivitas(
            f"GUI: Sesi '{rekap['nama_deck']}' ({self.__opsi.mode}) selesai — "
            f"{rekap['total_dijawab']} soal, akurasi {rekap['akurasi']}%."
        )
        self.__lbl_nomor.configure(text="Sesi selesai")
        menit_total, detik_total = divmod(durasi, 60)
        self.__lbl_timer.configure(
            text=f" {menit_total:02d}:{detik_total:02d}", text_color=tema.NAVY,
            fg_color=tema.NAVY_MUDA, image=tema.ikon("clock", tema.NAVY, 14),
        )
        self.__bar_progres.set(1)

        akurasi = float(rekap["akurasi"])
        if akurasi >= 80:
            judul, warna = "Luar biasa!", tema.HIJAU
        elif akurasi >= 50:
            judul, warna = "Bagus, terus berlatih!", "#B7791F"
        else:
            judul, warna = "Jangan menyerah!", tema.MERAH

        konten = self._kosongkan_badan()
        kartu = tema.kartu(konten, width=self.LEBAR_KONTEN)
        kartu.pack(fill="x")
        ctk.CTkLabel(
            kartu, text="", image=tema.ikon("trophy", tema.NAVY, 40), fg_color=tema.EMAS,
            corner_radius=28, width=84, height=84,
        ).pack(pady=(32, 10))
        ctk.CTkLabel(kartu, text=judul, font=tema.font(24, True), text_color=tema.TEKS).pack()
        ctk.CTkLabel(kartu, text=f"{akurasi:.0f}%", font=tema.font(48, True), text_color=warna).pack()
        ctk.CTkLabel(kartu, text="jawaban benar", font=tema.font(13), text_color=tema.REDUP).pack()

        baris = ctk.CTkFrame(kartu, fg_color="transparent")
        baris.pack(pady=(20, 10))
        menit, detik = divmod(durasi, 60)
        for nilai, keterangan in (
            (f"{rekap['total_benar']}/{rekap['total_dijawab']}", "Benar"),
            (f"{float(rekap['rata_rata_skor']):.0f}", "Rata-rata skor"),
            (f"{menit:02d}:{detik:02d}", "Durasi"),
        ):
            kotak = ctk.CTkFrame(baris, fg_color=tema.LATAR, corner_radius=12, width=170, height=78)
            kotak.pack(side="left", padx=6)
            kotak.pack_propagate(False)
            ctk.CTkLabel(kotak, text=nilai, font=tema.font(20, True), text_color=tema.TEKS).pack(pady=(14, 0))
            ctk.CTkLabel(kotak, text=keterangan, font=tema.font(12), text_color=tema.REDUP).pack()

        daftar = ctk.CTkFrame(kartu, fg_color="transparent")
        daftar.pack(fill="x", padx=40, pady=(14, 6))
        tema.label(daftar, "Ringkasan jawaban", font=tema.font(14, True)).pack(anchor="w", pady=(0, 6))
        for nomor, (soal, hasil) in enumerate(self.__rekam_soal, start=1):
            baris_soal = ctk.CTkFrame(daftar, fg_color=tema.LATAR, corner_radius=10)
            baris_soal.pack(fill="x", pady=3)
            warna_ikon = tema.HIJAU if hasil.benar else tema.MERAH
            ctk.CTkLabel(
                baris_soal, text="", image=tema.ikon("check" if hasil.benar else "x", "#FFFFFF", 14),
                fg_color=warna_ikon, corner_radius=11, width=22, height=22,
            ).pack(side="left", padx=(12, 10), pady=8)
            teks_soal = soal.teks if len(soal.teks) <= 85 else soal.teks[:84] + "…"
            ctk.CTkLabel(baris_soal, text=f"{nomor}. {teks_soal}", font=tema.font(13), text_color=tema.TEKS,
                         anchor="w").pack(side="left", fill="x", expand=True)
            ctk.CTkLabel(baris_soal, text=f"{hasil.skor:.0f}", font=tema.font(13, True),
                         text_color=warna_ikon).pack(side="right", padx=14)

        aksi = ctk.CTkFrame(kartu, fg_color="transparent")
        aksi.pack(pady=(16, 32))
        tema.tombol(aksi, "Ulangi Latihan", self._ulangi, "sekunder", nama_ikon="refresh", width=180, height=44).pack(
            side="left", padx=6
        )
        tema.tombol(aksi, "Selesai", self.__on_selesai, "aksen", nama_ikon="check", width=180, height=44).pack(
            side="left", padx=6
        )

    def _ulangi(self) -> None:
        if self.__deck is None:
            return
        deck = self.__repo.muat_deck(self.__deck.deck_id)
        if deck is not None:
            # ulangi dengan semua soal diacak, karena kartu tadi sudah dijadwalkan ulang
            opsi = OpsiLatihan(
                mode=OpsiLatihan.MODE_ACAK if self.__opsi.mode == OpsiLatihan.MODE_TERJADWAL else self.__opsi.mode,
                batas_waktu_detik=self.__opsi.batas_waktu_detik,
                penilai=self.__opsi.penilai,
                tanggal_ujian=self.__opsi.tanggal_ujian,
            )
            self.__lbl_skor.configure(text=" 0 benar")
            self.mulai(deck, opsi)

    # ------------------------------------------------------------------ keyboard & keluar

    def _pasang_tombol_keyboard(self) -> None:
        self._lepas_tombol_keyboard()
        akar = self.winfo_toplevel()
        for urutan, aksi in (
            ("<Return>", self._tekan_enter),
            ("<Control-Return>", lambda _e: self._kirim(None)),
            ("<Key>", self._tekan_huruf),
        ):
            self.__ikatan_tombol.append((urutan, akar.bind(urutan, aksi, add="+")))

    def _lepas_tombol_keyboard(self) -> None:
        akar = self.winfo_toplevel()
        for urutan, id_ikatan in self.__ikatan_tombol:
            try:
                akar.unbind(urutan, id_ikatan)
            except tk.TclError:
                pass
        self.__ikatan_tombol = []

    def _tekan_enter(self, _event: tk.Event) -> None:
        if self.__sudah_dijawab:
            self._tampilkan_soal()

    def _tekan_huruf(self, event: tk.Event) -> None:
        if self.__sudah_dijawab or self.__txt_esai is not None:
            return
        huruf = (event.char or "").upper()
        if huruf in self.__tombol_opsi:
            self._kirim(huruf)
        elif "Benar" in self.__tombol_opsi and "Salah" in self.__tombol_opsi and huruf in ("B", "S"):
            self._kirim("Benar" if huruf == "B" else "Salah")

    def _konfirmasi_keluar(self) -> None:
        dijawab = len(self.__rekam_soal)
        if self.__sesi is not None and self.__sesi.is_aktif and dijawab:
            if not messagebox.askyesno(
                "Keluar dari kuis?",
                f"{dijawab} jawaban yang sudah dikirim tetap tersimpan. Keluar sekarang?",
            ):
                return
        self.__on_selesai()

    def destroy(self) -> None:
        self._hentikan_timer()
        self._lepas_tombol_keyboard()
        super().destroy()

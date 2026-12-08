from __future__ import annotations

import tkinter as tk
import zlib
from functools import lru_cache
from pathlib import Path
from tkinter import ttk

import customtkinter as ctk
from PIL import Image

NAVY = "#0F2544"
NAVY_HOVER = "#1E3A66"
EMAS = "#E2C16B"
LATAR = "#F1F5F9"
KARTU = "#FFFFFF"
GARIS = "#E2E8F0"
TEKS = "#0F172A"
REDUP = "#64748B"
HIJAU = "#187A52"
MERAH = "#B93838"
BIRU = "#2563EB"
HIJAU_MUDA = "#E7F6EE"
MERAH_MUDA = "#FBECEC"
EMAS_MUDA = "#FBF4E0"
NAVY_MUDA = "#E8EEF7"

FOLDER_IKON = Path(__file__).resolve().parent.parent / "assets" / "icons"

# Treeview milik ttk tidak ikut diskalakan CustomTkinter, jadi ukurannya dihitung manual
UKURAN_TABEL = 14
TINGGI_BARIS_TABEL = 34
_skala = 1.0

# warna aksen kartu mata kuliah: (latar ikon, latar lembut)
PALET_MATA_KULIAH = [
    ("#2563EB", "#E8F0FE"),
    ("#0F8A7E", "#E3F5F2"),
    ("#7C3AED", "#F1EAFE"),
    ("#D9661F", "#FDEFE4"),
    ("#C2410C", "#FDECE6"),
    ("#0E7490", "#E2F4F8"),
]

# kata di nama mata kuliah -> nama file ikon
IKON_MATA_KULIAH = [
    (("objek", "oop", "pemrograman", "program"), "code"),
    (("struktur data", "algoritma", "sda"), "binary-tree"),
    (("kecerdasan", "artifisial", "machine", "ai"), "brain"),
    (("basis data", "database", "sql"), "database"),
    (("matematika", "kalkulus", "statistika", "aljabar"), "math-function"),
    (("bahasa", "english", "inggris"), "language"),
    (("fisika",), "atom"),
    (("kimia", "biologi"), "flask"),
    (("desain", "seni"), "palette"),
]


@lru_cache(maxsize=256)
def ikon(nama: str, warna: str = TEKS, ukuran: int = 20) -> ctk.CTkImage:
    """Ikon Tabler (PNG putih) yang diwarnai ulang sesuai `warna`."""
    gambar = Image.open(FOLDER_IKON / f"{nama}.png").convert("RGBA")
    berwarna = Image.new("RGBA", gambar.size, warna)
    berwarna.putalpha(gambar.getchannel("A"))
    return ctk.CTkImage(light_image=berwarna, dark_image=berwarna, size=(ukuran, ukuran))


def gaya_mata_kuliah(nama: str) -> tuple[str, str, str]:
    """(nama ikon, warna utama, warna lembut) yang konsisten untuk satu mata kuliah."""
    teks = nama.lower()
    nama_ikon = "books"
    for kata_kunci, file_ikon in IKON_MATA_KULIAH:
        if any(k in teks for k in kata_kunci):
            nama_ikon = file_ikon
            break
    utama, lembut = PALET_MATA_KULIAH[zlib.crc32(teks.encode()) % len(PALET_MATA_KULIAH)]
    return nama_ikon, utama, lembut


def terapkan_tema(root: tk.Misc) -> None:
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    # shortcut: skala dibaca sekali saat start, pindah ke monitor beda DPI butuh restart
    global _skala
    _skala = ctk.ScalingTracker.get_widget_scaling(root)

    # Treeview belum ada di CustomTkinter, jadi ditata lewat ttk agar warnanya senada
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(
        "Tabel.Treeview",
        background=KARTU,
        fieldbackground=KARTU,
        foreground=TEKS,
        borderwidth=0,
        rowheight=px(TINGGI_BARIS_TABEL),
        font=font_tabel(),
    )
    style.map(
        "Tabel.Treeview",
        background=[("selected", BIRU)],
        foreground=[("selected", "#FFFFFF")],
    )
    style.configure(
        "Tabel.Treeview.Heading",
        background=NAVY,
        foreground="#FFFFFF",
        relief="flat",
        padding=6,
        font=font_tabel(tebal=True),
    )
    style.map("Tabel.Treeview.Heading", background=[("active", NAVY_HOVER)])


@lru_cache(maxsize=64)
def font(ukuran: int = 13, tebal: bool = False) -> ctk.CTkFont:
    return ctk.CTkFont(size=ukuran, weight="bold" if tebal else "normal")


def px(nilai: int) -> int:
    """Ukuran piksel yang mengikuti skala layar, sama seperti widget CustomTkinter."""
    return round(nilai * _skala)


def font_tabel(tebal: bool = False) -> tuple[str, int, str]:
    """Font ttk dengan keluarga dan ukuran persis seperti teks CustomTkinter lainnya."""
    return font(UKURAN_TABEL, tebal).create_scaled_tuple(_skala)


def kepala_halaman(parent: tk.Misc, judul: str, subjudul: str = "") -> ctk.CTkFrame:
    wadah = ctk.CTkFrame(parent, fg_color="transparent")
    ctk.CTkLabel(
        wadah, text=judul, font=font(24, True), text_color=TEKS, anchor="w"
    ).pack(anchor="w")
    if subjudul:
        ctk.CTkLabel(
            wadah, text=subjudul, font=font(13), text_color=REDUP, anchor="w"
        ).pack(anchor="w", pady=(2, 0))
    return wadah


def lencana(
    parent: tk.Misc, teks: str, warna: str, latar: str, nama_ikon: str | None = None
) -> ctk.CTkLabel:
    return ctk.CTkLabel(
        parent,
        text=f" {teks}" if nama_ikon else teks,
        image=ikon(nama_ikon, warna, 14) if nama_ikon else None,
        compound="left",
        font=font(12, True),
        text_color=warna,
        fg_color=latar,
        corner_radius=10,
        height=24,
        padx=10,
    )


def kartu(parent: tk.Misc, **kw: object) -> ctk.CTkFrame:
    return ctk.CTkFrame(
        parent, fg_color=KARTU, corner_radius=12, border_width=1, border_color=GARIS, **kw
    )


def judul_kartu(parent: tk.Misc, teks: str) -> ctk.CTkLabel:
    return ctk.CTkLabel(parent, text=teks, font=font(14, True), text_color=NAVY, anchor="w")


def label(parent: tk.Misc, teks: str, redup: bool = False, **kw: object) -> ctk.CTkLabel:
    return ctk.CTkLabel(
        parent, text=teks, text_color=REDUP if redup else TEKS, anchor="w", **kw
    )


GAYA_TOMBOL = {
    "utama": (NAVY, NAVY_HOVER, "#FFFFFF"),
    "aksen": (EMAS, "#D4B054", NAVY),
    "sekunder": ("#E2E8F0", "#CBD5E1", TEKS),
    "bahaya": (MERAH, "#992E2E", "#FFFFFF"),
    "teks": ("transparent", NAVY_MUDA, NAVY),
}


def tombol(
    parent: tk.Misc,
    teks: str,
    perintah,
    gaya: str = "utama",
    nama_ikon: str | None = None,
    **kw: object,
) -> ctk.CTkButton:
    warna = GAYA_TOMBOL[gaya]
    kw.setdefault("corner_radius", 8)
    kw.setdefault("height", 34)
    kw.setdefault("font", font(13, True))
    if nama_ikon:
        kw.setdefault("image", ikon(nama_ikon, warna[2], 18))
        kw.setdefault("compound", "left")
        teks = f" {teks}" if teks else teks
    return ctk.CTkButton(
        parent,
        text=teks,
        command=perintah,
        fg_color=warna[0],
        hover_color=warna[1],
        text_color=warna[2],
        text_color_disabled="#94A3B8",
        **kw,
    )


def isian(parent: tk.Misc, **kw: object) -> ctk.CTkEntry:
    kw.setdefault("height", 34)
    return ctk.CTkEntry(parent, fg_color="#FFFFFF", border_color="#CBD5E1", text_color=TEKS, **kw)


def pilihan(parent: tk.Misc, nilai: list[str] | tuple[str, ...], **kw: object) -> ctk.CTkComboBox:
    kw.setdefault("state", "readonly")
    kw.setdefault("height", 34)
    return ctk.CTkComboBox(
        parent,
        values=list(nilai),
        fg_color="#FFFFFF",
        border_color="#CBD5E1",
        button_color=NAVY,
        button_hover_color=NAVY_HOVER,
        text_color=TEKS,
        dropdown_fg_color="#FFFFFF",
        dropdown_text_color=TEKS,
        dropdown_hover_color="#E2E8F0",
        **kw,
    )


def buat_tabel(
    parent: tk.Misc, kolom: list[tuple[str, str, int, str]], tinggi: int | None = None
) -> tuple[ctk.CTkFrame, ttk.Treeview]:
    """kolom: (id, judul, lebar, rata). Mengembalikan (wadah, treeview)."""
    wadah = ctk.CTkFrame(parent, fg_color="transparent")
    wadah.columnconfigure(0, weight=1)
    wadah.rowconfigure(0, weight=1)
    opsi = {"height": tinggi} if tinggi else {}
    tree = ttk.Treeview(
        wadah,
        columns=[k[0] for k in kolom],
        show="headings",
        selectmode="browse",
        style="Tabel.Treeview",
        **opsi,
    )
    terlebar = max(kolom, key=lambda k: k[2])[0]
    for kid, judul, lebar, rata in kolom:
        tree.heading(kid, text=judul)
        tree.column(kid, width=px(lebar), anchor=rata, stretch=(kid == terlebar))
    tree.grid(row=0, column=0, sticky="nsew")
    scroll = ctk.CTkScrollbar(wadah, command=tree.yview)
    scroll.grid(row=0, column=1, sticky="ns", padx=(4, 0))
    tree.configure(yscrollcommand=scroll.set)
    return wadah, tree


class PilihanSegmen(ctk.CTkFrame):
    """Pengganti CTkSegmentedButton: teks pilihan aktif dan tidak aktif sama-sama terbaca."""

    def __init__(
        self,
        parent: tk.Misc,
        nilai: list[str] | tuple[str, ...],
        command=None,
        tinggi: int = 36,
    ) -> None:
        super().__init__(parent, fg_color="#E2E8F0", corner_radius=10)
        self.__command = command
        self.__nilai_aktif = nilai[0]
        self.__tombol: dict[str, ctk.CTkButton] = {}
        for indeks, teks in enumerate(nilai):
            self.columnconfigure(indeks, weight=1, uniform="segmen")
            btn = ctk.CTkButton(
                self,
                text=teks,
                height=tinggi - 6,
                corner_radius=8,
                font=font(13, True),
                command=lambda t=teks: self.set(t, panggil=True),
            )
            btn.grid(row=0, column=indeks, sticky="ew", padx=3, pady=3)
            self.__tombol[teks] = btn
        self.set(self.__nilai_aktif)

    def get(self) -> str:
        return self.__nilai_aktif

    def set(self, teks: str, panggil: bool = False) -> None:
        self.__nilai_aktif = teks
        for kunci, btn in self.__tombol.items():
            aktif = kunci == teks
            btn.configure(
                fg_color=NAVY if aktif else "transparent",
                hover_color=NAVY_HOVER if aktif else "#CBD5E1",
                text_color="#FFFFFF" if aktif else TEKS,
            )
        if panggil and self.__command is not None:
            self.__command(teks)


def jadikan_klik(widget: tk.Misc, command, kartu_hover: ctk.CTkFrame | None = None) -> None:
    """Seluruh area widget (termasuk anaknya) bisa diklik, dengan efek hover pada kartu."""

    def masuk(_e: object) -> None:
        if kartu_hover is not None:
            kartu_hover.configure(border_color=NAVY)

    def keluar(_e: object) -> None:
        if kartu_hover is not None:
            kartu_hover.configure(border_color=GARIS)

    def pasang(w: tk.Misc) -> None:
        if isinstance(w, ctk.CTkButton):
            return
        w.bind("<Button-1>", lambda _e: command(), add="+")
        w.bind("<Enter>", masuk, add="+")
        w.bind("<Leave>", keluar, add="+")
        try:
            w.configure(cursor="hand2")
        except (tk.TclError, ValueError):
            pass
        for anak in w.winfo_children():
            pasang(anak)

    pasang(widget)

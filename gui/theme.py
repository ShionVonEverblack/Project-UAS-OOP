"""Tema visual BagBugBag: semua gaya ttk dan widget tk klasik diatur dari satu tempat.

Palet terinspirasi tampilan Wayground: plum gelap, krem hangat, dan aksen pink terang.
"""
from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

PLUM = "#3B142A"
PLUM_HOVER = "#592643"
PLUM_TEKAN = "#2A0E1E"
PINK = "#FF319F"
PINK_HOVER = "#FF5BB2"
PINK_TEKAN = "#E01C87"
PINK_LEMBUT = "#FBD9EA"
PEACH = "#FFC48A"

TINTA = PLUM
REDAM = "#7A5A6D"
GARIS = "#E6DDCB"
GARIS_TEGAS = "#CBBFAF"
GARIS_INDIKATOR = "#8A6E7E"
LATAR_JENDELA = "#F3EFDA"
PERMUKAAN = "#FAF7EB"
PERMUKAAN_REDUP = "#EFE9D2"
INPUT = "#FFFFFF"
TROUGH = "#E8E0C8"
NONAKTIF_TEKS = "#A08D98"
NONAKTIF_PINK = "#EBD3E0"
SCROLL = "#D5C9B3"
SCROLL_AKTIF = "#B3A38D"

# Urutan prioritas: font bulat yang ramah dulu, lalu yang pasti ada di Windows.
DAFTAR_FONT = (
    "DM Sans",
    "Poppins",
    "Nunito",
    "Trebuchet MS",
    "Segoe UI",
    "Helvetica",
    "DejaVu Sans",
    "Arial",
)
_keluarga_aktif = "Segoe UI"


def font_ui(ukuran: int = 10, tebal: bool = False) -> tuple:
    """Tuple font siap pakai untuk widget yang perlu font eksplisit."""
    return (_keluarga_aktif, ukuran, "bold") if tebal else (_keluarga_aktif, ukuran)


def _pilih_font(root: tk.Misc) -> str:
    tersedia = set(tkfont.families(root))
    for nama in DAFTAR_FONT:
        if nama in tersedia:
            return nama
    return tkfont.nametofont("TkDefaultFont").actual("family")


def terapkan_tema(root: tk.Tk) -> None:
    global _keluarga_aktif
    keluarga = _pilih_font(root)
    _keluarga_aktif = keluarga
    for nama in (
        "TkDefaultFont",
        "TkTextFont",
        "TkMenuFont",
        "TkHeadingFont",
        "TkCaptionFont",
        "TkTooltipFont",
    ):
        tkfont.nametofont(nama).configure(family=keluarga, size=10)

    root.configure(background=LATAR_JENDELA)
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")

    _gaya_dasar(style, keluarga)
    _gaya_tombol(style, keluarga)
    _gaya_input(style)
    _gaya_notebook(style, keluarga)
    _gaya_tabel(style, keluarga)
    _gaya_pilihan_dan_bar(style)
    _gaya_header_dan_status(style, keluarga)
    _gaya_widget_tk(root)


def _gaya_dasar(style: ttk.Style, keluarga: str) -> None:
    style.configure(".", background=PERMUKAAN, foreground=TINTA, font=(keluarga, 10))
    style.configure(
        "TFrame",
        background=PERMUKAAN,
        bordercolor=GARIS,
        lightcolor=GARIS,
        darkcolor=GARIS,
    )
    style.configure("TLabel", background=PERMUKAAN, foreground=TINTA)
    style.configure(
        "TLabelframe",
        background=PERMUKAAN,
        relief="solid",
        borderwidth=1,
        bordercolor=GARIS_TEGAS,
        lightcolor=GARIS_TEGAS,
        darkcolor=GARIS_TEGAS,
    )
    style.configure(
        "TLabelframe.Label",
        background=PERMUKAAN,
        foreground=PLUM,
        font=(keluarga, 10, "bold"),
    )
    style.configure("TSeparator", background=GARIS)


def _gaya_tombol(style: ttk.Style, keluarga: str) -> None:
    style.configure(
        "TButton",
        background=INPUT,
        foreground=PLUM,
        bordercolor=GARIS_TEGAS,
        lightcolor=INPUT,
        darkcolor=INPUT,
        focuscolor=PINK,
        padding=(12, 5),
        font=(keluarga, 10),
    )
    sekunder_bg = [
        ("disabled", PERMUKAAN_REDUP),
        ("pressed", PINK_LEMBUT),
        ("active", LATAR_JENDELA),
    ]
    style.map(
        "TButton",
        background=sekunder_bg,
        lightcolor=sekunder_bg,
        darkcolor=sekunder_bg,
        foreground=[("disabled", NONAKTIF_TEKS)],
        bordercolor=[("disabled", GARIS), ("active", PINK)],
    )

    style.configure(
        "Primary.TButton",
        background=PINK,
        foreground=PLUM,
        bordercolor=PINK,
        lightcolor=PINK,
        darkcolor=PINK,
        focuscolor=PLUM,
        padding=(14, 6),
        font=(keluarga, 10, "bold"),
    )
    primer_bg = [
        ("disabled", NONAKTIF_PINK),
        ("pressed", PINK_TEKAN),
        ("active", PINK_HOVER),
    ]
    style.map(
        "Primary.TButton",
        background=primer_bg,
        lightcolor=primer_bg,
        darkcolor=primer_bg,
        foreground=[("disabled", NONAKTIF_TEKS)],
        bordercolor=[("disabled", NONAKTIF_PINK), ("active", PINK_HOVER)],
    )


def _gaya_input(style: ttk.Style) -> None:
    dasar = dict(
        fieldbackground=INPUT,
        foreground=TINTA,
        bordercolor=GARIS_TEGAS,
        lightcolor=INPUT,
        darkcolor=INPUT,
        padding=4,
        insertcolor=TINTA,
        selectbackground=PINK_LEMBUT,
        selectforeground=TINTA,
    )
    peta = dict(
        bordercolor=[("focus", PINK), ("disabled", GARIS)],
        lightcolor=[("focus", PINK)],
        darkcolor=[("focus", PINK)],
        fieldbackground=[("disabled", PERMUKAAN_REDUP)],
        foreground=[("disabled", REDAM)],
    )
    style.configure("TEntry", **dasar)
    style.map("TEntry", **peta)

    style.configure("TCombobox", **dasar, background=PERMUKAAN_REDUP, arrowcolor=PLUM)
    style.map(
        "TCombobox",
        fieldbackground=[("readonly", INPUT), ("disabled", PERMUKAAN_REDUP)],
        selectbackground=[("readonly", INPUT)],
        selectforeground=[("readonly", TINTA)],
        background=[("active", LATAR_JENDELA), ("readonly", PERMUKAAN_REDUP)],
        arrowcolor=[("disabled", NONAKTIF_TEKS)],
        bordercolor=peta["bordercolor"],
        lightcolor=peta["lightcolor"],
        darkcolor=peta["darkcolor"],
        foreground=peta["foreground"],
    )

    style.configure("TSpinbox", **dasar, background=PERMUKAAN_REDUP, arrowcolor=PLUM)
    style.map("TSpinbox", **peta)


def _gaya_notebook(style: ttk.Style, keluarga: str) -> None:
    style.configure(
        "TNotebook",
        background=LATAR_JENDELA,
        bordercolor=GARIS_TEGAS,
        lightcolor=GARIS_TEGAS,
        darkcolor=GARIS_TEGAS,
        tabmargins=(0, 0, 0, 0),
        borderwidth=1,
    )
    style.configure(
        "TNotebook.Tab",
        background=TROUGH,
        foreground=REDAM,
        bordercolor=GARIS_TEGAS,
        lightcolor=TROUGH,
        darkcolor=TROUGH,
        padding=(18, 8),
        font=(keluarga, 10, "bold"),
    )
    style.map(
        "TNotebook.Tab",
        padding=[("selected", (18, 8))],
        background=[("selected", PERMUKAAN), ("active", LATAR_JENDELA)],
        foreground=[("selected", PLUM), ("active", PLUM)],
        lightcolor=[("selected", PINK)],
        darkcolor=[("selected", PERMUKAAN)],
        expand=[("selected", (0, 0, 0, 0))],
    )


def _gaya_tabel(style: ttk.Style, keluarga: str) -> None:
    style.configure(
        "Treeview",
        background=INPUT,
        fieldbackground=INPUT,
        foreground=TINTA,
        rowheight=26,
        borderwidth=1,
        bordercolor=GARIS_TEGAS,
        lightcolor=GARIS_TEGAS,
        darkcolor=GARIS_TEGAS,
        font=(keluarga, 10),
    )
    style.map(
        "Treeview",
        background=[("selected", PINK_LEMBUT)],
        foreground=[("selected", PLUM)],
    )
    style.configure(
        "Treeview.Heading",
        background=PERMUKAAN_REDUP,
        foreground=PLUM,
        relief="flat",
        padding=(6, 6),
        bordercolor=GARIS,
        lightcolor=PERMUKAAN_REDUP,
        darkcolor=PERMUKAAN_REDUP,
        font=(keluarga, 10, "bold"),
    )
    style.map("Treeview.Heading", background=[("active", LATAR_JENDELA)])

    for arah in ("Vertical", "Horizontal"):
        style.configure(
            f"{arah}.TScrollbar",
            background=SCROLL,
            troughcolor=PERMUKAAN_REDUP,
            bordercolor=PERMUKAAN_REDUP,
            lightcolor=SCROLL,
            darkcolor=SCROLL,
            arrowcolor=REDAM,
            arrowsize=14,
            relief="flat",
            borderwidth=0,
        )
        style.map(
            f"{arah}.TScrollbar",
            background=[("active", SCROLL_AKTIF), ("pressed", REDAM)],
            lightcolor=[("active", SCROLL_AKTIF), ("pressed", REDAM)],
            darkcolor=[("active", SCROLL_AKTIF), ("pressed", REDAM)],
        )


def _gaya_pilihan_dan_bar(style: ttk.Style) -> None:
    for jenis in ("TRadiobutton", "TCheckbutton"):
        style.configure(
            jenis,
            background=PERMUKAAN,
            foreground=TINTA,
            indicatorbackground=INPUT,
            indicatorforeground=INPUT,
            focuscolor=PERMUKAAN,
            upperbordercolor=GARIS_INDIKATOR,
            lowerbordercolor=GARIS_INDIKATOR,
            indicatorsize=14,
            indicatordiameter=14,
            indicatormargin=(2, 1, 7, 1),
            padding=(4, 1),
        )
        style.map(
            jenis,
            background=[("active", PERMUKAAN)],
            indicatorbackground=[("selected", PINK), ("active", PINK_LEMBUT)],
            indicatorforeground=[("selected", INPUT)],
            foreground=[("disabled", NONAKTIF_TEKS)],
        )

    style.configure(
        "Horizontal.TProgressbar",
        troughcolor=TROUGH,
        background=PINK,
        bordercolor=TROUGH,
        lightcolor=PINK,
        darkcolor=PINK,
        thickness=10,
    )


def _gaya_header_dan_status(style: ttk.Style, keluarga: str) -> None:
    style.configure("Header.TFrame", background=PLUM)
    style.configure(
        "HeaderTitle.TLabel",
        background=PLUM,
        foreground=LATAR_JENDELA,
        font=(keluarga, 18, "bold"),
    )
    style.configure(
        "HeaderSub.TLabel",
        background=PLUM,
        foreground=PEACH,
        font=(keluarga, 9),
    )
    style.configure(
        "Status.TLabel",
        background=LATAR_JENDELA,
        foreground=REDAM,
        font=(keluarga, 9),
    )


def _gaya_widget_tk(root: tk.Tk) -> None:
    opsi = {
        "*Text.background": INPUT,
        "*Text.foreground": TINTA,
        "*Text.font": "TkTextFont",
        "*Text.relief": "flat",
        "*Text.borderWidth": 0,
        "*Text.highlightThickness": 1,
        "*Text.highlightBackground": GARIS_TEGAS,
        "*Text.highlightColor": PINK,
        "*Text.insertBackground": TINTA,
        "*Text.selectBackground": PINK_LEMBUT,
        "*Text.selectForeground": TINTA,
        "*Text.padX": 8,
        "*Text.padY": 6,
        "*TCombobox*Listbox.background": INPUT,
        "*TCombobox*Listbox.foreground": TINTA,
        "*TCombobox*Listbox.font": "TkTextFont",
        "*TCombobox*Listbox.selectBackground": PINK_LEMBUT,
        "*TCombobox*Listbox.selectForeground": PLUM,
        "*TCombobox*Listbox.relief": "flat",
        "*TCombobox*Listbox.borderWidth": 0,
        "*Toplevel.background": PERMUKAAN,
    }
    for pola, nilai in opsi.items():
        root.option_add(pola, nilai)

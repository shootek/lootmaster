"""Paleta, czcionki i styl ttk. Te same barwy co motyw ``ash-and-blood`` wersji tekstowej."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

from models.item import ItemRarity

BG = "#140e10"
SURFACE = "#1c1416"
PANEL = "#2a1c1f"
BOOST = "#3a2428"
BORDER = "#4a3034"
FG = "#e7d7c3"
MUTED = "#a89888"
DIM = "#6f6058"
GOLD = "#c6a15a"
GOLD_BRIGHT = "#e0b15a"
BLOOD = "#8c3a3a"
BLOOD_BRIGHT = "#b04848"
ERROR = "#a33b3b"
SUCCESS = "#7d9a62"
SUCCESS_BRIGHT = "#96b878"
BROWN = "#6e4a32"
CURSOR_FG = "#1a1008"

RARITY_COLORS = {
    ItemRarity.COMMON: "#b7b1aa",
    ItemRarity.UNCOMMON: "#7d9a62",
    ItemRarity.RARE: "#79a9d6",
    ItemRarity.EPIC: "#b07adf",
    ItemRarity.LEGENDARY: "#e0b15a",
}

# Warianty przycisków: (tło, tło po najechaniu, kolor tekstu)
BUTTON_VARIANTS = {
    "default": (PANEL, BOOST, FG),
    "primary": ("#5a2a2c", BLOOD, "#f3e6d4"),
    "success": ("#3d4a30", "#55693f", "#f3e6d4"),
    "warning": ("#5a4526", "#7a5d30", "#f3e6d4"),
    "error": ("#5c2224", ERROR, "#f3e6d4"),
}


def hp_color(current: int, maximum: int) -> str:
    if maximum <= 0 or current <= 0:
        return "#8c2f2f"
    ratio = current / maximum
    if ratio < 0.35:
        return "#c45a3a"
    if ratio < 0.6:
        return GOLD
    return SUCCESS


class Fonts:
    """Czcionki tworzone po starcie Tk (wymagają istniejącego okna)."""

    def __init__(self, root: tk.Misc) -> None:
        families = set(tkfont.families(root))
        serif = next((f for f in ("Cambria", "Georgia", "Times New Roman") if f in families), "TkHeadingFont")
        sans = next((f for f in ("Segoe UI", "Helvetica", "Arial") if f in families), "TkDefaultFont")
        mono = next((f for f in ("Cascadia Mono", "Consolas", "Courier New") if f in families), "TkFixedFont")
        self.serif = serif
        self.sans = sans
        self.body = tkfont.Font(root, family=sans, size=11)
        self.small = tkfont.Font(root, family=sans, size=9)
        self.bold = tkfont.Font(root, family=sans, size=11, weight="bold")
        self.button = tkfont.Font(root, family=sans, size=11, weight="bold")
        self.title = tkfont.Font(root, family=serif, size=20, weight="bold")
        self.section = tkfont.Font(root, family=serif, size=15, weight="bold")
        self.banner = tkfont.Font(root, family=serif, size=54, weight="bold")
        self.subbanner = tkfont.Font(root, family=serif, size=17, slant="italic")
        self.big_number = tkfont.Font(root, family=serif, size=40, weight="bold")
        self.mono = tkfont.Font(root, family=mono, size=10)


def apply_ttk_style(root: tk.Tk, fonts: Fonts, *, scale: float = 1.0) -> ttk.Style:
    root.configure(bg=BG)
    root.option_add("*Font", fonts.body)
    root.option_add("*TCombobox*Listbox.background", PANEL)
    root.option_add("*TCombobox*Listbox.foreground", FG)

    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BG, foreground=FG, fieldbackground=SURFACE, bordercolor=BORDER)

    style.configure(
        "Treeview",
        background=SURFACE,
        fieldbackground=SURFACE,
        foreground=FG,
        rowheight=round(30 * scale),
        borderwidth=0,
        font=fonts.body,
    )
    style.map(
        "Treeview",
        background=[("selected", "focus", GOLD_BRIGHT), ("selected", "!focus", BOOST)],
        foreground=[("selected", "focus", CURSOR_FG), ("selected", "!focus", FG)],
    )
    style.configure(
        "Treeview.Heading",
        background=PANEL,
        foreground=GOLD,
        relief="flat",
        font=fonts.bold,
        padding=(8, 6),
    )
    style.map("Treeview.Heading", background=[("active", BOOST)])
    style.layout("Treeview", [("Treeview.treearea", {"sticky": "nswe"})])

    style.configure(
        "Vertical.TScrollbar",
        background=PANEL,
        troughcolor=SURFACE,
        bordercolor=SURFACE,
        arrowcolor=MUTED,
        gripcount=0,
    )
    style.map("Vertical.TScrollbar", background=[("active", BOOST)])

    style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 0, 0, 0))
    style.configure(
        "TNotebook.Tab",
        background=SURFACE,
        foreground=MUTED,
        padding=(22, 8),
        font=fonts.bold,
        borderwidth=0,
    )
    style.map(
        "TNotebook.Tab",
        background=[("selected", PANEL), ("active", BOOST)],
        foreground=[("selected", GOLD_BRIGHT), ("active", FG)],
    )
    return style

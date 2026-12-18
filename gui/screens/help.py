"""Sterowanie myszą i klawiaturą oraz krótki opis ekranów."""

from __future__ import annotations

import tkinter as tk

from gui import theme
from gui.screens.base import Screen
from gui.widgets import AnimatedButton, Panel

SECTIONS = [
    (
        "Nawigacja",
        [
            ("Mysz", "Klik wybiera i zatwierdza. Dwuklik na wierszu tabeli wykonuje jej główną akcję."),
            ("Tab / Shift+Tab", "Przechodzi między polami i przyciskami."),
            ("Strzałki", "Góra i dół przesuwają wybór. Na końcu listy fokus schodzi do przycisków."),
            ("← →", "W filtrach zmieniają wartość, w sklepie i historii zmieniają zakładkę."),
            ("Enter / Spacja", "Zatwierdza podświetlony przycisk."),
            ("Esc", "Wraca. W menu głównym przy okazji zapisuje grę. W oknie — anuluje."),
            ("1–9, F1", "Skróty menu głównego. Litery w stopce to skróty bieżącego ekranu."),
        ],
    ),
    ("Postać", [("S / Z / W", "Wydają punkt rozwoju."), ("O", "Ognisko leczy połowę maksymalnego zdrowia.")]),
    (
        "Ekwipunek",
        [("E / Z / U", "Wyposaż, zdejmij, użyj mikstury."), ("Sloty", "Jeden przedmiot na slot: broń, zbroja, hełm, akcesorium.")],
    ),
    ("Sklep", [("Potwierdzenie", "Kupno i sprzedaż pytają o zgodę."), ("Cena", "Sprzedaż zwraca połowę ceny katalogowej.")]),
    (
        "Zlecenia",
        [
            ("Szansa", "Zależy od siły, zręczności, wytrzymałości i trudności."),
            ("Blokada", "Przy zerowym zdrowiu albo za niskim poziomie wyprawa się nie zacznie."),
        ],
    ),
]


class HelpScreen(Screen):
    title = "Pomoc"
    hints = [("Esc", "Wróć")]

    def __init__(self, app) -> None:
        super().__init__(app)
        panel = Panel(self, "Księga skrótów")
        panel.pack(fill="both", expand=True)
        bg = theme.SURFACE
        grid = panel.body
        grid.columnconfigure(1, weight=1)
        row = 0
        for title, lines in SECTIONS:
            tk.Label(grid, text=title, bg=bg, fg=theme.GOLD_BRIGHT, font=self.fonts.section).grid(
                row=row, column=0, columnspan=2, sticky="w", pady=(10 if row else 0, 4)
            )
            row += 1
            for key, text in lines:
                tk.Label(grid, text=key, bg=theme.BOOST, fg=theme.GOLD, font=self.fonts.small, padx=8).grid(
                    row=row, column=0, sticky="w", pady=2
                )
                tk.Label(grid, text=text, bg=bg, fg=theme.FG, font=self.fonts.body, anchor="w").grid(
                    row=row, column=1, sticky="w", padx=(14, 0)
                )
                row += 1
        self.back_btn = AnimatedButton(grid, "Wróć", self.back)
        self.back_btn.grid(row=row, column=0, sticky="w", pady=(16, 0))

    def initial_focus(self):
        return self.back_btn

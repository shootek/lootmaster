"""Menu główne: rozdroże łowcy i dziennik ostatnich wypraw."""

from __future__ import annotations

import tkinter as tk

from gui import theme
from gui.screens.base import Screen
from gui.widgets import AnimatedButton, Column, Panel, Row, Table, WrapLabel


class GameMenuScreen(Screen):
    title = "Menu"
    hints = [("1–9", "Skok do pozycji"), ("Enter", "Otwórz"), ("F1", "Pomoc"), ("Esc", "Zapis i powrót")]

    def __init__(self, app) -> None:
        super().__init__(app)
        self.columnconfigure(0, weight=2, uniform="m")
        self.columnconfigure(1, weight=3, uniform="m")
        self.rowconfigure(0, weight=1)

        menu = Panel(self, "Co czynisz, łowco?")
        menu.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        entries = [
            ("Postać", "Karta, punkty rozwoju, ognisko", self.open_character, "primary"),
            ("Ekwipunek", "Sakwa, sprzęt, mikstury", self.open_inventory, "primary"),
            ("Sklep", "Kupno i sprzedaż", self.open_shop, "primary"),
            ("Tablica zleceń", "Wyprawy na potwory", self.open_quests, "primary"),
            ("Historia", "Wyprawy, handel, bilans", self.open_history, "primary"),
            ("Statystyki", "Osiągnięcia, eksport, kopia", self.open_stats, "primary"),
            ("Pomoc", "Sterowanie i zasady", self.open_help, "default"),
            ("Zapis i powrót", "Wróć do strony tytułowej", self.save_back, "default"),
            ("Wyjście", "Zapisz i zamknij grę", self.quit_game, "error"),
        ]
        self.buttons: list[AnimatedButton] = []
        for index, (label, sub, command, variant) in enumerate(entries, start=1):
            button = AnimatedButton(menu.body, f"{index}   {label}", command, variant=variant, anchor="w")
            button.pack(fill="x", pady=3)
            self.buttons.append(button)
            self.shortcuts[str(index)] = command
            button.bind("<Enter>", lambda _e, s=sub: self.tip.configure(text=s), add="+")
            button.bind("<FocusIn>", lambda _e, s=sub: self.tip.configure(text=s), add="+")
        self.tip = tk.Label(menu.body, text="", bg=theme.SURFACE, fg=theme.MUTED, font=self.fonts.small, anchor="w")
        self.tip.pack(fill="x", pady=(10, 0))
        self.shortcuts["f1"] = self.open_help

        journal = Panel(self, "Dziennik łowcy")
        journal.grid(row=0, column=1, sticky="nsew")
        self.greeting = WrapLabel(journal.body, "", bg=theme.SURFACE, fg=theme.FG, font=self.fonts.body)
        self.greeting.pack(fill="x")
        tk.Label(journal.body, text="Ostatnie wyprawy", bg=theme.SURFACE, fg=theme.GOLD, font=self.fonts.bold).pack(
            anchor="w", pady=(14, 6)
        )
        self.recent = Table(
            journal.body,
            [
                Column("date", "Data", 150),
                Column("quest", "Zlecenie", 200, stretch=True),
                Column("result", "Wynik", 90),
                Column("gold", "Złoto", 70, anchor="e"),
            ],
            tag_colors={"ok": theme.SUCCESS_BRIGHT, "fail": theme.BLOOD_BRIGHT},
            height=6,
        )
        self.recent.tree.configure(takefocus=0)
        self.recent.pack(fill="both", expand=True)
        self.empty = self.hint(journal.body, "")
        self.empty.pack(anchor="w", pady=(6, 0))

    def initial_focus(self):
        return self.buttons[0]

    def reload(self) -> None:
        self.app.refresh_status_visibility()
        snap = self.store.snapshot
        if snap.exists:
            mood = (
                "Rany jeszcze krwawią. Ognisko albo mikstura postawią cię na nogi."
                if snap.current_health < snap.max_health / 2
                else "Stal naostrzona, sakwa pełna nadziei."
            )
            points = (
                f" Masz {snap.unspent_points} niewydane punkty rozwoju — zajrzyj na kartę postaci."
                if snap.unspent_points
                else ""
            )
            self.greeting.set_text(f"{snap.name}, {snap.class_label.lower()} poziomu {snap.level}. {mood}{points}")
        character_id = self.store.character_id()
        records = self.controllers.expedition.history(character_id)[:6] if character_id else []
        self.recent.set_rows(
            [
                Row(
                    str(r.id),
                    (r.created_at, r.quest_name, "sukces" if r.success else "porażka", str(r.gold_gained)),
                    "ok" if r.success else "fail",
                )
                for r in records
            ]
        )
        self.empty.configure(text="" if records else "Żadnej wyprawy. Tablica zleceń czeka.")

    def _go(self, module: str, cls: str) -> None:
        import importlib

        self.app.push(getattr(importlib.import_module(f"gui.screens.{module}"), cls))

    def open_character(self) -> None:
        self._go("character", "CharacterScreen")

    def open_inventory(self) -> None:
        self._go("inventory", "InventoryScreen")

    def open_shop(self) -> None:
        self._go("shop", "ShopScreen")

    def open_quests(self) -> None:
        self._go("quests", "QuestScreen")

    def open_history(self) -> None:
        self._go("history", "HistoryScreen")

    def open_stats(self) -> None:
        self._go("stats", "StatsScreen")

    def open_help(self) -> None:
        self._go("help", "HelpScreen")

    def save_back(self) -> None:
        result = self.controllers.character.save()
        self.app.toast(result.message)
        self.app.pop()

    def back(self) -> None:
        self.save_back()

    def quit_game(self) -> None:
        self.app.quit_game()

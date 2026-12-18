"""Historia wypraw, transakcji i zbiorcze statystyki."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from gui import theme
from gui.formatting import TRANSACTION_LABELS
from gui.screens.base import Screen
from gui.widgets import AnimatedBar, AnimatedButton, Column, CountLabel, Panel, Row, Table


class HistoryScreen(Screen):
    title = "Historia"
    hints = [("←→", "Zakładka"), ("Esc", "Wróć")]

    def __init__(self, app) -> None:
        super().__init__(app)
        self.book = ttk.Notebook(self)
        self.book.pack(fill="both", expand=True)

        exp_tab = tk.Frame(self.book, bg=theme.BG)
        tx_tab = tk.Frame(self.book, bg=theme.BG)
        stats_tab = tk.Frame(self.book, bg=theme.BG)
        self.book.add(exp_tab, text="Wyprawy")
        self.book.add(tx_tab, text="Handel")
        self.book.add(stats_tab, text="Statystyki")

        self.expeditions = Table(
            exp_tab,
            [
                Column("date", "Data", 150),
                Column("quest", "Zlecenie", 200, stretch=True),
                Column("result", "Wynik", 90),
                Column("chance", "Szansa", 70, anchor="e"),
                Column("gold", "Złoto", 70, anchor="e"),
                Column("xp", "XP", 60, anchor="e"),
                Column("wound", "Rana", 60, anchor="e"),
                Column("loot", "Łup", 160),
            ],
            tag_colors={"ok": theme.SUCCESS_BRIGHT, "fail": theme.BLOOD_BRIGHT},
        )
        self.expeditions.pack(fill="both", expand=True, pady=(10, 0))
        self.transactions = Table(
            tx_tab,
            [
                Column("date", "Data", 150),
                Column("kind", "Rodzaj", 100),
                Column("item", "Przedmiot", 220, stretch=True),
                Column("qty", "Sztuk", 60, anchor="e"),
                Column("price", "Cena", 80, anchor="e"),
                Column("total", "Suma", 80, anchor="e"),
            ],
            tag_colors={"KUPNO": theme.FG, "SPRZEDAZ": theme.GOLD},
        )
        self.transactions.pack(fill="both", expand=True, pady=(10, 0))

        panel = Panel(stats_tab, "Bilans")
        panel.pack(fill="both", expand=True, pady=(10, 0))
        self.counters: dict[str, CountLabel] = {}
        tiles = tk.Frame(panel.body, bg=theme.SURFACE)
        tiles.pack(fill="x")
        for index, (key, label) in enumerate(
            (
                ("completed", "Ukończone wyprawy"),
                ("successes", "Sukcesy"),
                ("failures", "Porażki"),
                ("total_gold", "Zdobyte złoto"),
                ("total_xp", "Zdobyte doświadczenie"),
                ("hardest", "Najtrudniejszy sukces"),
                ("levels", "Zdobyte poziomy"),
            )
        ):
            tile = tk.Frame(tiles, bg=theme.PANEL, padx=16, pady=10)
            tile.grid(row=index // 4, column=index % 4, sticky="nsew", padx=5, pady=5)
            tiles.columnconfigure(index % 4, weight=1)
            tk.Label(tile, text=label, bg=theme.PANEL, fg=theme.MUTED, font=self.fonts.small).pack(anchor="w")
            counter = CountLabel(tile, bg=theme.PANEL, fg=theme.GOLD_BRIGHT, font=self.fonts.title)
            counter.pack(anchor="w")
            self.counters[key] = counter
        tk.Label(panel.body, text="Skuteczność", bg=theme.SURFACE, fg=theme.MUTED, font=self.fonts.small).pack(
            anchor="w", pady=(14, 2)
        )
        self.ratio = AnimatedBar(panel.body, height=24)
        self.ratio.pack(fill="x")
        self.hint(panel.body, "Złoto i doświadczenie liczą tylko wyprawy. Handel jest w osobnej zakładce.").pack(
            anchor="w", pady=(12, 0)
        )

        AnimatedButton(self, "Wróć", self.back).pack(anchor="w", pady=(10, 0))
        for table in (self.expeditions, self.transactions):
            table.tree.bind("<Left>", lambda _e: (self._turn(-1), "break")[1])
            table.tree.bind("<Right>", lambda _e: (self._turn(1), "break")[1])
        self.book.bind("<Left>", lambda _e: (self._turn(-1), "break")[1])
        self.book.bind("<Right>", lambda _e: (self._turn(1), "break")[1])
        self.book.bind("<<NotebookTabChanged>>", lambda _e: self._focus_tab())

    def initial_focus(self):
        return self.expeditions

    def _turn(self, step: int) -> None:
        self.book.select((self.book.index("current") + step) % 3)

    def _focus_tab(self) -> None:
        index = self.book.index("current")
        if index == 0:
            self.expeditions.focus_table()
        elif index == 1:
            self.transactions.focus_table()
        else:
            self.book.focus_set()

    def reload(self) -> None:
        character_id = self.store.character_id()
        if character_id is None:
            return
        self.expeditions.set_rows(
            [
                Row(
                    str(r.id),
                    (
                        r.created_at,
                        r.quest_name,
                        "sukces" if r.success else "porażka",
                        f"{r.success_chance}%",
                        str(r.gold_gained),
                        str(r.xp_gained),
                        str(r.health_lost),
                        r.reward_item_name or "—",
                    ),
                    "ok" if r.success else "fail",
                )
                for r in self.controllers.expedition.history(character_id)
            ]
        )
        self.transactions.set_rows(
            [
                Row(
                    str(r.id),
                    (
                        r.created_at,
                        TRANSACTION_LABELS.get(r.transaction_type, r.transaction_type),
                        r.item_name,
                        str(r.quantity),
                        str(r.unit_price),
                        str(r.total_price),
                    ),
                    r.transaction_type,
                )
                for r in self.controllers.shop.transactions(character_id)
            ]
        )
        stats = self.controllers.expedition.statistics(character_id)
        values = {
            "completed": stats.completed,
            "successes": stats.successes,
            "failures": stats.failures,
            "total_gold": stats.total_gold,
            "total_xp": stats.total_xp,
            "hardest": stats.highest_success_difficulty,
            "levels": max(0, self.store.snapshot.level - 1),
        }
        for key, value in values.items():
            self.counters[key].set_value(value)
        rate = round(100 * stats.successes / stats.completed) if stats.completed else 0
        self.ratio.set(rate, 100, theme.SUCCESS, f"{rate}% udanych wypraw" if stats.completed else "brak wypraw")

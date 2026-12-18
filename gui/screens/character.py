"""Karta postaci, punkty rozwoju i odpoczynek."""

from __future__ import annotations

import tkinter as tk

from config import HP_PER_ENDURANCE_POINT, LEVEL_HP, POINTS_PER_LEVEL
from gui import theme
from gui.screens.base import Screen
from gui.store import Snapshot
from gui.widgets import AnimatedButton, CountLabel, Panel, WrapLabel, flash_widget

STATS = (("strength", "Siła", "s"), ("agility", "Zręczność", "z"), ("endurance", "Wytrzymałość", "w"))


class CharacterScreen(Screen):
    title = "Postać"
    hints = [("S / Z / W", "Wydaj punkt"), ("O", "Odpocznij"), ("Esc", "Wróć")]

    def __init__(self, app) -> None:
        super().__init__(app)
        self.columnconfigure(0, weight=3, uniform="c")
        self.columnconfigure(1, weight=2, uniform="c")
        self.rowconfigure(0, weight=1)
        bg = theme.SURFACE

        sheet = Panel(self, "Karta")
        sheet.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        grid = sheet.body
        grid.columnconfigure(1, weight=1)
        self.values: dict[str, tk.Label] = {}

        def line(row: int, key: str, label: str) -> None:
            tk.Label(grid, text=label, bg=bg, fg=theme.MUTED, font=self.fonts.body).grid(row=row, column=0, sticky="w", pady=3)
            value = tk.Label(grid, text="", bg=bg, fg=theme.FG, font=self.fonts.bold, anchor="w")
            value.grid(row=row, column=1, columnspan=3, sticky="w", padx=(20, 0))
            self.values[key] = value

        line(0, "name", "Imię")
        line(1, "class_label", "Klasa")
        line(2, "level", "Poziom")
        line(3, "xp", "Doświadczenie")
        line(4, "health", "Zdrowie")
        tk.Frame(grid, bg=theme.BORDER, height=1).grid(row=5, column=0, columnspan=4, sticky="ew", pady=12)

        tk.Label(grid, text="Cecha", bg=bg, fg=theme.DIM, font=self.fonts.small).grid(row=6, column=0, sticky="w")
        tk.Label(grid, text="Bazowo", bg=bg, fg=theme.DIM, font=self.fonts.small).grid(row=6, column=1, sticky="w", padx=(20, 0))
        tk.Label(grid, text="Ze sprzętem", bg=bg, fg=theme.DIM, font=self.fonts.small).grid(row=6, column=2, sticky="w")
        self.base: dict[str, CountLabel] = {}
        self.effective: dict[str, CountLabel] = {}
        self.spend_buttons: dict[str, AnimatedButton] = {}
        for index, (key, label, shortcut) in enumerate(STATS):
            row = 7 + index
            tk.Label(grid, text=label, bg=bg, fg=theme.FG, font=self.fonts.body).grid(row=row, column=0, sticky="w", pady=4)
            base = CountLabel(grid, bg=bg, fg=theme.FG, font=self.fonts.section)
            base.grid(row=row, column=1, sticky="w", padx=(20, 0))
            eff = CountLabel(grid, bg=bg, fg=theme.GOLD, font=self.fonts.section)
            eff.grid(row=row, column=2, sticky="w")
            button = AnimatedButton(grid, f"+ {label}", lambda k=key: self.spend(k), variant="primary", small=True)
            button.grid(row=row, column=3, sticky="e", padx=(10, 0))
            self.base[key], self.effective[key], self.spend_buttons[key] = base, eff, button
            self.shortcuts[shortcut] = lambda k=key: self.spend(k)
        self.points_hint = tk.Label(grid, text="", bg=bg, fg=theme.GOLD_BRIGHT, font=self.fonts.body)
        self.points_hint.grid(row=10, column=0, columnspan=4, sticky="w", pady=(10, 0))

        tk.Frame(grid, bg=theme.BORDER, height=1).grid(row=11, column=0, columnspan=4, sticky="ew", pady=12)
        for index, (key, label) in enumerate(
            (("weapon", "Broń"), ("armor", "Zbroja"), ("helmet", "Hełm"), ("accessory", "Akcesorium"))
        ):
            line(12 + index, key, label)

        notes = Panel(self, "Droga")
        notes.grid(row=0, column=1, sticky="nsew")
        WrapLabel(notes.body, self._story(), bg=bg, fg=theme.FG, font=self.fonts.body).pack(fill="x")
        actions = tk.Frame(notes.body, bg=bg)
        actions.pack(side="bottom", fill="x")
        self.rest_btn = AnimatedButton(actions, "Odpocznij przy ognisku", self.rest, variant="success")
        self.rest_btn.pack(fill="x", pady=3)
        AnimatedButton(actions, "Wróć", self.back).pack(fill="x", pady=3)
        self.shortcuts["o"] = self.rest

        self._render(Snapshot(), self.store.snapshot, frozenset(Snapshot.__dataclass_fields__), animate=False)
        unsubscribe = self.store.subscribe(lambda o, n, c: self._render(o, n, c))
        self.bind("<Destroy>", lambda e: unsubscribe() if e.widget is self else None)

    @staticmethod
    def _story() -> str:
        return "\n".join(
            [
                "Klasa daje tylko statystyki startowe. Dalszy wzrost wybierasz sam.",
                "",
                f"Każdy poziom daje {POINTS_PER_LEVEL} punkty rozwoju i +{LEVEL_HP} zdrowia.",
                "Punkt siły albo zręczności podnosi szansę wyprawy.",
                f"Punkt wytrzymałości daje +{HP_PER_ENDURANCE_POINT} zdrowia i mniejszą ranę po porażce.",
                "",
                "Próg następnego poziomu rośnie o 100 XP za każdy posiadany poziom.",
                "Poziom 2 kosztuje 100 XP, poziom 3 kolejne 200 XP, poziom 4 kolejne 300 XP.",
                "",
                "Ognisko przywraca połowę maksymalnego zdrowia.",
            ]
        )

    def initial_focus(self):
        return self.rest_btn

    def _render(self, old: Snapshot, new: Snapshot, changed: frozenset[str], *, animate: bool = True) -> None:
        """Zmienia tylko pola z ``changed``. Zmienione wartości krótko błyskają."""
        text = {
            "name": new.name,
            "class_label": new.class_label,
            "level": str(new.level),
            "xp": "maksimum" if new.xp_for_next == 0 else f"{new.xp_into_level} / {new.xp_for_next}",
            "health": f"{new.current_health} / {new.max_health}",
            "weapon": new.weapon,
            "armor": new.armor,
            "helmet": new.helmet,
            "accessory": new.accessory,
        }
        sources = {
            "xp": {"xp_into_level", "xp_for_next"},
            "health": {"current_health", "max_health"},
        }
        for key, label in self.values.items():
            if sources.get(key, {key}) & changed:
                label.configure(text=text[key])
                if animate:
                    flash_widget(label, theme.GOLD_BRIGHT)
        for key, _label, _s in STATS:
            if key in changed:
                self.base[key].set_value(getattr(new, key), animate=animate)
            if f"effective_{key}" in changed:
                self.effective[key].set_value(getattr(new, f"effective_{key}"), animate=animate)
        if "unspent_points" in changed or not animate:
            for button in self.spend_buttons.values():
                button.set_disabled(new.unspent_points <= 0)
            self.points_hint.configure(
                text=f"Do rozdania: {new.unspent_points} pkt" if new.unspent_points else "Brak punktów do rozdania."
            )
            if not new.unspent_points:
                self.points_hint.configure(fg=theme.DIM)
            else:
                self.points_hint.configure(fg=theme.GOLD_BRIGHT)
        if {"current_health", "max_health"} & changed or not animate:
            self.rest_btn.set_text(
                "Zdrowie pełne" if new.current_health >= new.max_health else "Odpocznij przy ognisku"
            )

    def spend(self, stat: str) -> None:
        self.act(self.controllers.character.spend(stat))

    def rest(self) -> None:
        self.act(self.controllers.character.rest())

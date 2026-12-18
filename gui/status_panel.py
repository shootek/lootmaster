"""Pasek stanu postaci. Jeden egzemplarz na całe okno.

Subskrybuje ``GameStore`` i przy każdej zmianie aktualizuje wyłącznie
elementy odpowiadające zmienionym polom migawki.
"""

from __future__ import annotations

import tkinter as tk

from gui import theme
from gui.anim import pulse, mix
from gui.store import GameStore, Snapshot
from gui.widgets import AnimatedBar, CountLabel, app_of, flash_widget


class StatusPanel(tk.Frame):
    def __init__(self, parent: tk.Misc, store: GameStore) -> None:
        super().__init__(parent, bg=theme.SURFACE, highlightthickness=1, highlightbackground=theme.BORDER)
        root = app_of(parent)
        fonts = root.fonts
        self.store = store
        self.animator = root.animator
        bg = theme.SURFACE

        left = tk.Frame(self, bg=bg)
        left.pack(side="left", fill="y", padx=(16, 10), pady=10)
        self.name = tk.Label(left, text="", bg=bg, fg=theme.GOLD_BRIGHT, font=fonts.section, anchor="w")
        self.name.pack(anchor="w")
        row = tk.Frame(left, bg=bg)
        row.pack(anchor="w")
        self.cls = tk.Label(row, text="", bg=bg, fg=theme.MUTED, font=fonts.body)
        self.cls.pack(side="left")
        self.level = tk.Label(
            row, text="", bg=theme.BLOOD, fg="#f3e6d4", font=fonts.bold, padx=8, pady=1
        )
        self.level.pack(side="left", padx=(8, 0))

        bars = tk.Frame(self, bg=bg)
        bars.pack(side="left", fill="both", expand=True, padx=10, pady=12)
        bars.columnconfigure(1, weight=1)
        tk.Label(bars, text="Zdrowie", bg=bg, fg=theme.MUTED, font=fonts.small).grid(row=0, column=0, sticky="w")
        self.hp = AnimatedBar(bars, height=20, trail_color="#e8d6a8")
        self.hp.grid(row=0, column=1, sticky="ew", padx=(10, 0), pady=2)
        tk.Label(bars, text="Doświadczenie", bg=bg, fg=theme.MUTED, font=fonts.small).grid(
            row=1, column=0, sticky="w"
        )
        self.xp = AnimatedBar(bars, height=14, trail_color="#f0d890")
        self.xp.grid(row=1, column=1, sticky="ew", padx=(10, 0), pady=2)
        self.warning = tk.Label(bars, text="", bg=bg, fg=theme.BLOOD_BRIGHT, font=fonts.small, anchor="w")
        self.warning.grid(row=2, column=0, columnspan=2, sticky="w")

        money = tk.Frame(self, bg=bg)
        money.pack(side="left", fill="y", padx=10, pady=10)
        tk.Label(money, text="ZŁOTO", bg=bg, fg=theme.MUTED, font=fonts.small).grid(row=0, column=0, sticky="w")
        self.gold = CountLabel(money, bg=bg, fg=theme.GOLD_BRIGHT, font=fonts.section, width=5, anchor="w")
        self.gold.grid(row=1, column=0, sticky="w", padx=(0, 18))
        tk.Label(money, text="PUNKTY", bg=bg, fg=theme.MUTED, font=fonts.small).grid(row=0, column=1, sticky="w")
        self.points = CountLabel(money, bg=bg, fg=theme.FG, font=fonts.section, width=3, anchor="w")
        self.points.grid(row=1, column=1, sticky="w")

        gear = tk.Frame(self, bg=bg)
        gear.pack(side="left", fill="y", padx=(10, 16), pady=10)
        self.gear: dict[str, tk.Label] = {}
        for index, (key, label) in enumerate(
            (("weapon", "Broń"), ("armor", "Zbroja"), ("helmet", "Hełm"), ("accessory", "Akcesorium"))
        ):
            tk.Label(gear, text=label, bg=bg, fg=theme.DIM, font=fonts.small).grid(
                row=index // 2, column=(index % 2) * 2, sticky="w", padx=(0, 6)
            )
            value = tk.Label(gear, text="", bg=bg, fg=theme.FG, font=fonts.small, anchor="w", width=18)
            value.grid(row=index // 2, column=(index % 2) * 2 + 1, sticky="w", padx=(0, 12))
            self.gear[key] = value

        # paski dostają tylko miejsce, które zostaje po złocie i ekwipunku
        for frame in (bars, money, gear):
            frame.pack_forget()
        gear.pack(side="right", fill="y", padx=(10, 16), pady=10)
        money.pack(side="right", fill="y", padx=10, pady=10)
        bars.pack(side="left", fill="both", expand=True, padx=10, pady=12)

        self._render(Snapshot(), store.snapshot, frozenset(Snapshot.__dataclass_fields__), animate=False)
        self._unsubscribe = store.subscribe(lambda o, n, c: self._render(o, n, c))
        self.bind("<Destroy>", lambda e: self._unsubscribe() if e.widget is self else None)

    def _render(self, old: Snapshot, new: Snapshot, changed: frozenset[str], *, animate: bool = True) -> None:
        """Aktualizuje tylko to, co wskazuje ``changed``."""
        if {"name"} & changed:
            self.name.configure(text=new.name or "Księga jest pusta")
        if {"class_label"} & changed:
            self.cls.configure(text=new.class_label)
        if "level" in changed:
            self.level.configure(text=f"poziom {new.level}" if new.exists else "")
            if animate and new.level > old.level > 0:
                self._celebrate_level()
        if {"current_health", "max_health"} & changed:
            self.hp.set(
                new.current_health,
                new.max_health,
                theme.hp_color(new.current_health, new.max_health),
                f"{new.current_health} / {new.max_health}",
                animate=animate,
            )
            dead = new.exists and new.current_health <= 0
            self.warning.configure(text="Nie ustoisz na nogach. Odpocznij albo wypij miksturę." if dead else "")
            if animate and new.current_health < old.current_health:
                flash_widget(self, theme.BLOOD_BRIGHT, prop="highlightbackground", duration=700)
        if {"xp_into_level", "xp_for_next"} & changed:
            maxed = new.xp_for_next == 0 and new.exists
            goal = new.xp_for_next or 1
            current = goal if maxed else new.xp_into_level
            text = "maksymalny poziom" if maxed else f"{new.xp_into_level} / {new.xp_for_next}"
            leveled = animate and new.level > old.level
            if leveled:
                # najpierw dopełnij pasek do końca, potem zacznij od nowa
                self.xp.set(1, 1, theme.GOLD_BRIGHT, "AWANS!", animate=True)
                self.after(800, lambda: self.xp.set(current, goal, theme.GOLD, text, animate=True))
            else:
                self.xp.set(current, goal, theme.GOLD, text if new.exists else "", animate=animate)
        if "gold" in changed:
            self.gold.set_value(new.gold, animate=animate)
        if "unspent_points" in changed:
            self.points.set_value(new.unspent_points, animate=animate)
            self.points.configure(fg=theme.GOLD_BRIGHT if new.unspent_points else theme.FG)
            self.points._base_fg = theme.GOLD_BRIGHT if new.unspent_points else theme.FG
        for key, label in self.gear.items():
            if key in changed:
                label.configure(text=getattr(new, key))
                if animate:
                    flash_widget(label, theme.GOLD_BRIGHT)

    def _celebrate_level(self) -> None:
        base = theme.BLOOD

        def step(phase: float) -> None:
            self.level.configure(bg=mix(base, theme.GOLD_BRIGHT, pulse(phase)))

        self.animator.loop(("level", str(self)), 500, step, owner=self.level)
        self.after(2000, lambda: (self.animator.cancel(("level", str(self))), self.level.configure(bg=base)))

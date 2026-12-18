"""Bilans wypraw, osiągnięcia, eksport i kopia bazy."""

from __future__ import annotations

import tkinter as tk

from gui import theme
from gui.anim import mix
from gui.screens.base import Screen
from gui.widgets import AnimatedButton, CountLabel, Panel


class StatsScreen(Screen):
    title = "Statystyki"
    hints = [("X", "Eksport karty"), ("K", "Kopia bazy"), ("Esc", "Wróć")]

    def __init__(self, app) -> None:
        super().__init__(app)
        self.columnconfigure(0, weight=2, uniform="s")
        self.columnconfigure(1, weight=3, uniform="s")
        self.rowconfigure(0, weight=1)
        bg = theme.SURFACE

        sheet = Panel(self, "Bilans")
        sheet.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        self.counters: dict[str, CountLabel] = {}
        for row, (key, label) in enumerate(
            (
                ("completed", "Wyprawy"),
                ("successes", "Zwycięstwa"),
                ("failures", "Porażki"),
                ("total_gold", "Złoto z wypraw"),
                ("total_xp", "Doświadczenie z wypraw"),
                ("levels", "Zdobyte poziomy"),
                ("hardest", "Najtrudniejszy sukces"),
            )
        ):
            tk.Label(sheet.body, text=label, bg=bg, fg=theme.MUTED, font=self.fonts.body).grid(
                row=row, column=0, sticky="w", pady=4
            )
            counter = CountLabel(sheet.body, bg=bg, fg=theme.GOLD_BRIGHT, font=self.fonts.section)
            counter.grid(row=row, column=1, sticky="e", padx=(24, 0))
            self.counters[key] = counter
        sheet.body.columnconfigure(1, weight=1)
        self.hint(sheet.body, "Liczby biorą się z historii w bazie, nie z bieżącej sesji.").grid(
            row=8, column=0, columnspan=2, sticky="w", pady=(14, 0)
        )

        deeds = Panel(self, "Osiągnięcia")
        deeds.grid(row=0, column=1, sticky="nsew")
        self.progress = tk.Label(deeds.body, text="", bg=bg, fg=theme.GOLD, font=self.fonts.bold, anchor="w")
        self.progress.pack(fill="x", pady=(0, 6))
        self.list_frame = tk.Frame(deeds.body, bg=bg)
        self.list_frame.pack(fill="both", expand=True)
        self.rows: dict[str, tuple[tk.Label, tk.Label, tk.Label, bool]] = {}

        actions = tk.Frame(deeds.body, bg=bg)
        actions.pack(side="bottom", fill="x", pady=(10, 0))
        self.export_btn = AnimatedButton(actions, "Eksport karty do JSON", self.export, variant="primary")
        self.export_btn.pack(side="left")
        AnimatedButton(actions, "Kopia zapasowa bazy", self.backup).pack(side="left", padx=8)
        AnimatedButton(actions, "Wróć", self.back).pack(side="left")
        self.shortcuts.update({"x": self.export, "k": self.backup})

    def initial_focus(self):
        return self.export_btn

    def reload(self) -> None:
        stats = self.controllers.character.statistics()
        if stats is None:
            return
        values = {
            "completed": stats.completed,
            "successes": stats.successes,
            "failures": stats.failures,
            "total_gold": stats.total_gold,
            "total_xp": stats.total_xp,
            "levels": max(0, self.store.snapshot.level - 1),
            "hardest": stats.highest_success_difficulty,
        }
        for key, value in values.items():
            self.counters[key].set_value(value)
        self._render_achievements()

    def _render_achievements(self) -> None:
        achievements = self.controllers.character.achievement_list()
        unlocked = sum(1 for a in achievements if a.unlocked)
        self.progress.configure(text=f"Odblokowane: {unlocked} / {len(achievements)}" if achievements else "Brak osiągnięć w katalogu.")
        bg = theme.SURFACE
        for row, achievement in enumerate(achievements):
            existing = self.rows.get(achievement.code)
            if existing is None:
                mark = tk.Label(self.list_frame, bg=bg, font=self.fonts.section)
                mark.grid(row=row * 2, column=0, rowspan=2, sticky="n", padx=(0, 10))
                name = tk.Label(self.list_frame, text=achievement.name, bg=bg, font=self.fonts.bold, anchor="w")
                name.grid(row=row * 2, column=1, sticky="w")
                desc = tk.Label(self.list_frame, text=achievement.description, bg=bg, fg=theme.MUTED, font=self.fonts.small, anchor="w")
                desc.grid(row=row * 2 + 1, column=1, sticky="w", pady=(0, 6))
                self._paint(mark, name, achievement.unlocked, animate=False)
                self.rows[achievement.code] = (mark, name, desc, achievement.unlocked)
            elif existing[3] != achievement.unlocked:
                # tylko świeżo odblokowane osiągnięcie dostaje animację
                self._paint(existing[0], existing[1], achievement.unlocked, animate=True)
                self.rows[achievement.code] = (*existing[:3], achievement.unlocked)

    def _paint(self, mark: tk.Label, name: tk.Label, unlocked: bool, *, animate: bool) -> None:
        mark.configure(text="●" if unlocked else "○")
        target_mark = theme.GOLD_BRIGHT if unlocked else theme.DIM
        target_name = theme.FG if unlocked else theme.DIM
        if not animate:
            mark.configure(fg=target_mark)
            name.configure(fg=target_name)
            return

        def step(p: float) -> None:
            mark.configure(fg=mix("#ffffff", target_mark, p))
            name.configure(fg=mix(theme.GOLD_BRIGHT, target_name, p))

        self.app.animator.tween(("deed", str(mark)), 1200, step, owner=mark)

    def export(self) -> None:
        self.tell(self.controllers.character.export_stats())

    def backup(self) -> None:
        self.tell(self.controllers.character.backup())

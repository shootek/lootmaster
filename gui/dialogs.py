"""Okna modalne rysowane wewnątrz głównego okna: potwierdzenie, szczegóły, wynik wyprawy."""

from __future__ import annotations

import random
import tkinter as tk
from collections.abc import Callable

from gui import theme
from gui.anim import ease_in_cubic, ease_out_back, ease_out_cubic, mix
from gui.formatting import item_lines
from gui.widgets import AnimatedButton, app_of
from models.expedition_result import ExpeditionResult
from models.item import Item


SHADE_ALPHA = 0.6


class Modal(tk.Toplevel):
    """Wspólna podstawa okien. Przyciemnia tło, wjeżdża z góry, trzyma fokus w sobie.

    Przyciemnienie to półprzezroczyste okno bez ramki nałożone na obszar
    aplikacji. Samo okno dialogowe leży nad nim i podąża za oknem głównym.
    """

    def __init__(self, root: tk.Misc, title: str, *, accent: str = theme.GOLD, width: int = 520) -> None:
        self.app = app_of(root)
        self._previous_focus = self.app.focus_get()
        self.shade = tk.Toplevel(self.app, bg="#000000")
        self.shade.overrideredirect(True)
        self.shade.transient(self.app)
        self._set_alpha(self.shade, 0.0)
        self.shade.bind("<Button-1>", lambda _e: "break")

        super().__init__(self.app, bg=theme.PANEL, highlightthickness=2, highlightbackground=accent)
        self.overrideredirect(True)
        self.transient(self.app)
        self.withdraw()
        self.accent = accent
        self._closing = False
        self._offset = 0.0  # przesunięcie w pionie podczas animacji (px)
        head = tk.Frame(self, bg=theme.PANEL)
        head.pack(fill="x", padx=22, pady=(16, 0))
        self.title_label = tk.Label(head, text=title, bg=theme.PANEL, fg=accent, font=self.app.fonts.section)
        self.title_label.pack(side="left")
        tk.Frame(self, bg=theme.BORDER, height=1).pack(fill="x", padx=22, pady=(10, 0))
        self.body = tk.Frame(self, bg=theme.PANEL)
        self.body.pack(fill="both", expand=True, padx=22, pady=14)
        self.actions = tk.Frame(self, bg=theme.PANEL)
        self.actions.pack(fill="x", padx=22, pady=(0, 18))
        self.buttons: list[AnimatedButton] = []
        self.width = round(width * self.app.scale)
        self.app.modals.append(self)

    @staticmethod
    def _set_alpha(window: tk.Toplevel, value: float) -> None:
        try:
            window.attributes("-alpha", value)
        except tk.TclError:
            pass

    def add_button(self, text: str, command: Callable[[], None], *, variant: str = "default") -> AnimatedButton:
        button = AnimatedButton(self.actions, text, command, variant=variant)
        button.pack(side="right", padx=(8, 0))
        self.buttons.append(button)  # kolejność tworzenia = od prawej do lewej na ekranie
        return button

    def raise_above(self) -> None:
        """Okna bez ramki nie trzymają się nad właścicielem na Windowsie — podnosimy je jawnie."""
        self.shade.lift(self.app)
        self.lift(self.shade)

    def follow(self) -> None:
        """Ustawia cień i okno względem obszaru okna głównego (także po przesunięciu)."""
        app = self.app
        x, y = app.winfo_rootx(), app.winfo_rooty()
        w, h = app.winfo_width(), app.winfo_height()
        self.shade.geometry(f"{w}x{h}+{x}+{y}")
        self.update_idletasks()
        mh = self.winfo_reqheight()
        mx = x + (w - self.width) // 2
        my = y + (h - mh) // 2 + round(self._offset)
        self.geometry(f"{self.width}x{mh}+{mx}+{my}")

    def open(self, focus: AnimatedButton | None = None) -> None:
        self._offset = -60
        self.follow()
        self.deiconify()
        self.raise_above()
        self._trap_focus()
        try:
            self.grab_set()
        except tk.TclError:
            pass

        def drop(p: float) -> None:
            self._offset = -60 * (1 - p)
            self.follow()
            self._set_alpha(self.shade, SHADE_ALPHA * min(1.0, p * 1.4))
            self._set_alpha(self, min(1.0, 0.2 + p))

        self.app.animator.tween(("modal", str(self)), 380, drop, easing=ease_out_back, owner=self)
        self._fade_title()
        target = focus or (self.buttons[0] if self.buttons else self)
        self.focus_force()
        target.focus_set()

    def _fade_title(self) -> None:
        def step(p: float) -> None:
            self.title_label.configure(fg=mix(theme.PANEL, self.accent, p))

        self.app.animator.tween(("modal-title", str(self)), 450, step, owner=self.title_label)

    def _trap_focus(self) -> None:
        ring = list(reversed(self.buttons))  # kolejność wizualna: od lewej

        def move(widget: tk.Misc, step: int) -> str:
            focusable = [b for b in ring if not b.disabled]
            if focusable:
                index = focusable.index(widget) if widget in focusable else 0
                focusable[(index + step) % len(focusable)].focus_set()
            return "break"

        for button in ring:
            for key, step in (("<Left>", -1), ("<Up>", -1), ("<Shift-Tab>", -1), ("<Right>", 1), ("<Down>", 1), ("<Tab>", 1)):
                button.bind(key, lambda _e, b=button, s=step: move(b, s))

    def cancel(self) -> None:
        """Escape. Podklasy decydują, co znaczy anulowanie."""
        self.close()

    def close(self, then: Callable[[], None] | None = None) -> None:
        if self._closing:
            return
        self._closing = True
        try:
            self.grab_release()
        except tk.TclError:
            pass
        if self in self.app.modals:
            self.app.modals.remove(self)

        def lift(p: float) -> None:
            self._offset = -40 * p
            self.follow()
            self._set_alpha(self.shade, SHADE_ALPHA * (1 - p))
            self._set_alpha(self, 1 - p)

        def done() -> None:
            self.shade.destroy()
            self.destroy()
            if self.app.modals:
                self.app.modals[-1].grab_set()
                self.app.modals[-1].focus_force()
            elif self._previous_focus is not None:
                self.app.focus_force()
                try:
                    if self._previous_focus.winfo_exists():
                        self._previous_focus.focus_set()
                except tk.TclError:
                    pass
            if then:
                then()

        self.app.animator.tween(("modal", str(self)), 180, lift, easing=ease_in_cubic, on_done=done, owner=self)


class ConfirmDialog(Modal):
    """Pyta o potwierdzenie. Escape i „Nie” oznaczają odmowę."""

    def __init__(
        self,
        root: tk.Misc,
        message: str,
        on_result: Callable[[bool], None],
        *,
        title: str = "Potwierdzenie",
        danger: bool = False,
    ) -> None:
        super().__init__(root, title, accent=theme.BLOOD_BRIGHT if danger else theme.GOLD)
        self.on_result = on_result
        tk.Label(
            self.body,
            text=message,
            bg=theme.PANEL,
            fg=theme.FG,
            font=self.app.fonts.body,
            wraplength=self.width - 60,
            justify="left",
            anchor="w",
        ).pack(fill="x")
        no = self.add_button("Nie", lambda: self._answer(False))
        yes = self.add_button("Tak", lambda: self._answer(True), variant="error" if danger else "success")
        # przy ryzykownej decyzji domyślnie podświetlone jest „Nie”, jak w wersji tekstowej
        self.open(focus=no if danger else yes)

    def _answer(self, value: bool) -> None:
        self.close(lambda: self.on_result(value))

    def cancel(self) -> None:
        self._answer(False)


class ItemDetailDialog(Modal):
    def __init__(self, root: tk.Misc, item: Item, *, quantity: int | None = None, equipped: bool = False) -> None:
        color = theme.RARITY_COLORS[item.rarity]
        super().__init__(root, item.name, accent=color)
        fonts = self.app.fonts
        tk.Label(
            self.body,
            text=f"{item.rarity_label} · {item.category_label}",
            bg=theme.PANEL,
            fg=color,
            font=fonts.bold,
        ).pack(anchor="w")
        tk.Label(
            self.body,
            text=item.description,
            bg=theme.PANEL,
            fg=theme.FG,
            font=fonts.body,
            wraplength=self.width - 60,
            justify="left",
        ).pack(anchor="w", pady=(8, 12))
        grid = tk.Frame(self.body, bg=theme.PANEL)
        grid.pack(fill="x")
        for row, (label, value) in enumerate(item_lines(item, quantity=quantity)):
            tk.Label(grid, text=label, bg=theme.PANEL, fg=theme.MUTED, font=fonts.body).grid(row=row, column=0, sticky="w")
            tk.Label(grid, text=value, bg=theme.PANEL, fg=theme.FG, font=fonts.bold).grid(
                row=row, column=1, sticky="w", padx=(18, 0)
            )
        if equipped:
            tk.Label(
                self.body, text="Ten przedmiot jest teraz założony.", bg=theme.PANEL, fg=theme.GOLD, font=fonts.body
            ).pack(anchor="w", pady=(10, 0))
        self.add_button("Zamknij", self.close, variant="primary")
        self.open()


class OutcomeDialog(Modal):
    """Wynik wyprawy. Najpierw animowany rzut na tle szansy, potem werdykt i szczegóły.

    Rzut pochodzi z usługi wyprawy. Animacja tylko go pokazuje — losowe
    „przeskoki” znacznika są czysto wizualne.
    """

    TRACK_H = 34

    def __init__(self, root: tk.Misc, result: ExpeditionResult, message: str, on_close: Callable[[], None]) -> None:
        accent = theme.SUCCESS_BRIGHT if result.success else theme.BLOOD_BRIGHT
        super().__init__(root, "Zlecenie przyjęte. Obyś wrócił z tej wyprawy.", accent=theme.GOLD, width=620)
        self.result = result
        self.final_accent = accent
        self.on_close = on_close
        fonts = self.app.fonts

        top = tk.Frame(self.body, bg=theme.PANEL)
        top.pack(fill="x")
        self.number = tk.Label(top, text="—", bg=theme.PANEL, fg=theme.FG, font=fonts.big_number, width=4)
        self.number.pack(side="left")
        info = tk.Frame(top, bg=theme.PANEL)
        info.pack(side="left", fill="x", expand=True, padx=(10, 0))
        tk.Label(info, text=result.quest_name, bg=theme.PANEL, fg=theme.FG, font=fonts.section, anchor="w").pack(fill="x")
        tk.Label(
            info,
            text=f"Szansa powodzenia: {result.success_chance}%  ·  sukces, gdy rzut ≤ szansa",
            bg=theme.PANEL,
            fg=theme.MUTED,
            font=fonts.small,
            anchor="w",
        ).pack(fill="x")
        self.verdict = tk.Label(info, text="Rzut kośćmi…", bg=theme.PANEL, fg=theme.MUTED, font=fonts.title, anchor="w")
        self.verdict.pack(fill="x", pady=(4, 0))

        self.track_h = round(self.TRACK_H * self.app.scale)
        self.label_gap = round(14 * self.app.scale)
        self.track = tk.Canvas(
            self.body, height=self.track_h + 2 * self.label_gap + 8, bg=theme.PANEL, highlightthickness=0
        )
        self.track.pack(fill="x", pady=(14, 6))
        self.track.bind("<Configure>", lambda _e: self._draw_track())
        self.marker_value = 50.0

        self.details = tk.Frame(self.body, bg=theme.PANEL)
        self.details.pack(fill="x", pady=(8, 0))
        self.message = tk.Label(
            self.details,
            text=message,
            bg=theme.PANEL,
            fg=theme.PANEL,
            font=fonts.body,
            wraplength=self.width - 60,
            justify="left",
            anchor="w",
        )
        self.message.pack(fill="x")
        stats = tk.Frame(self.details, bg=theme.PANEL)
        stats.pack(fill="x", pady=(10, 0))
        cells = [
            ("Złoto", f"+{result.gold_gained}" if result.gold_gained else "0"),
            ("Doświadczenie", f"+{result.xp_gained}" if result.xp_gained else "0"),
            ("Utracone zdrowie", str(result.health_lost)),
            ("Łup", result.reward_item_name or "brak"),
            ("Poziom", str(result.new_level)),
            ("Zdrowie", f"{result.current_health}/{result.max_health}"),
        ]
        self.fade_labels: list[tuple[tk.Label, str]] = [(self.message, theme.FG)]
        for index, (label, value) in enumerate(cells):
            cell = tk.Frame(stats, bg=theme.PANEL)
            cell.grid(row=index // 3, column=index % 3, sticky="w", padx=(0, 26), pady=3)
            a = tk.Label(cell, text=label, bg=theme.PANEL, fg=theme.PANEL, font=fonts.small)
            a.pack(anchor="w")
            b = tk.Label(cell, text=value, bg=theme.PANEL, fg=theme.PANEL, font=fonts.bold)
            b.pack(anchor="w")
            self.fade_labels += [(a, theme.MUTED), (b, theme.FG)]

        self.close_button = self.add_button("Zamknij", self.cancel, variant="primary")
        self.bind_all_keys()
        self.open(focus=self.close_button)
        self._finished = False
        self._roll()

    def bind_all_keys(self) -> None:
        # Enter w trakcie rzutu przewija animację do końca, po rzucie zamyka okno.
        self.close_button.bind("<Return>", lambda _e: (self.cancel(), "break")[1])
        self.close_button.bind("<space>", lambda _e: (self.cancel(), "break")[1])

    def _x(self, value: float) -> float:
        w = max(10, self.track.winfo_width())
        return 6 + (w - 12) * (value - 1) / 99

    def _draw_track(self) -> None:
        c = self.track
        c.delete("all")
        w = c.winfo_width()
        h = self.track_h
        chance = self.result.success_chance
        c.create_rectangle(6, 8, w - 6, 8 + h, fill="#3a1c1e", outline=theme.BORDER)
        c.create_rectangle(6, 8, self._x(chance + 0.5), 8 + h, fill="#2f3d26", outline="")
        c.create_line(self._x(chance + 0.5), 4, self._x(chance + 0.5), 12 + h, fill=theme.GOLD, width=2)
        small = self.app.fonts.small
        # skrajne podpisy znikają, gdy nachodziłyby na podpis szansy
        if chance > 10:
            c.create_text(self._x(1), 8 + h + self.label_gap, text="1", fill=theme.DIM, font=small, anchor="w")
        if chance < 88:
            c.create_text(self._x(100), 8 + h + self.label_gap, text="100", fill=theme.DIM, font=small, anchor="e")
        c.create_text(self._x(chance + 0.5), 8 + h + self.label_gap, text=f"{chance}%", fill=theme.GOLD, font=small)
        c.create_text(12, 8 + h / 2, text="SUKCES", fill="#6f8a58", font=small, anchor="w")
        c.create_text(w - 12, 8 + h / 2, text="PORAŻKA", fill="#9a5050", font=small, anchor="e")
        x = self._x(self.marker_value)
        c.create_polygon(x - 9, 0, x + 9, 0, x, 14, fill=theme.FG, outline="", tags="marker")
        c.create_line(x, 8, x, 8 + h, fill=theme.FG, width=3, tags="marker")

    def _move_marker(self, value: float) -> None:
        dx = self._x(value) - self._x(self.marker_value)
        self.marker_value = value
        self.track.move("marker", dx, 0)

    def _roll(self) -> None:
        final = self.result.roll
        rng = random.Random()
        # kilka losowych przystanków, coraz bliżej wyniku
        stops = [rng.randint(1, 100) for _ in range(5)] + [final]
        state = {"from": self.marker_value, "i": 0}

        def next_leg() -> None:
            if self._finished:
                return
            if state["i"] >= len(stops):
                self._reveal()
                return
            start = state["from"]
            target = stops[state["i"]]
            state["i"] += 1
            last = state["i"] == len(stops)
            duration = 170 + state["i"] * 55 + (260 if last else 0)

            def step(p: float, s=start, t=target) -> None:
                v = s + (t - s) * p
                self._move_marker(v)
                self.number.configure(text=str(max(1, min(100, round(v)))))

            def done(t=target) -> None:
                state["from"] = t
                next_leg()

            self.app.animator.tween(
                ("roll", str(self)), duration, step, easing=ease_out_cubic, on_done=done, owner=self
            )

        next_leg()

    def _reveal(self) -> None:
        if self._finished:
            return
        self._finished = True
        self.app.animator.cancel(("roll", str(self)))
        self._move_marker(self.result.roll)
        self.number.configure(text=str(self.result.roll), fg=self.final_accent)
        self.verdict.configure(
            text="ZWYCIĘSTWO" if self.result.success else "PORAŻKA — RANA",
            fg=self.final_accent,
        )
        self.title_label.configure(text="Zwycięstwo" if self.result.success else "Rana")
        self.accent = self.final_accent
        self.configure(highlightbackground=self.final_accent)
        self._fade_title()

        def fade(p: float) -> None:
            for label, color in self.fade_labels:
                label.configure(fg=mix(theme.PANEL, color, p))

        self.app.animator.tween(("reveal", str(self)), 600, fade, owner=self)

        def pop(p: float) -> None:
            # krótkie „uderzenie” liczby: rozjaśnienie i powrót
            self.number.configure(fg=mix(theme.FG, self.final_accent, p))

        self.app.animator.tween(("pop", str(self)), 500, pop, owner=self.number)

    def cancel(self) -> None:
        if not self._finished:
            self._reveal()
            return
        self.close(self.on_close)

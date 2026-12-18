"""Ekran tytułowy i tworzenie postaci."""

from __future__ import annotations

import tkinter as tk

from gui import theme
from gui.anim import mix, pulse
from gui.dialogs import ConfirmDialog
from gui.screens.base import Screen
from gui.widgets import AnimatedBar, AnimatedButton, Panel, WrapLabel, bind_arrow_focus, flash_widget
from models.character import CLASS_PRESETS


class TitleScreen(Screen):
    title = ""
    shows_status = False
    hints = [("Enter", "Zatwierdź"), ("↑↓", "Wybór"), ("N", "Nowa postać"), ("Esc", "Wyjście")]

    def __init__(self, app) -> None:
        super().__init__(app)
        wrap = tk.Frame(self, bg=theme.BG)
        wrap.place(relx=0.5, rely=0.46, anchor="center")
        self.ornament = tk.Label(wrap, text="†", bg=theme.BG, fg=theme.BLOOD_BRIGHT, font=self.fonts.big_number)
        self.banner = tk.Label(wrap, text="LOOTMASTER", bg=theme.BG, fg=theme.GOLD, font=self.fonts.banner)
        self.sub = tk.Label(wrap, text="Księga łowcy potworów", bg=theme.BG, fg=theme.MUTED, font=self.fonts.subbanner)
        self.flavor = tk.Label(
            wrap,
            text="Twoja stal jest gotowa. Niech noc nie zastanie cię bez broni.",
            bg=theme.BG,
            fg=theme.FG,
            font=self.fonts.body,
        )
        self.ornament.pack()
        self.banner.pack()
        self.sub.pack()
        tk.Frame(wrap, bg=theme.BORDER, height=1, width=420).pack(pady=18)
        self.flavor.pack(pady=(0, 22))
        self.continue_btn = AnimatedButton(wrap, "Kontynuuj", self.continue_game, variant="success", width=22)
        self.new_btn = AnimatedButton(wrap, "Nowa postać", self.new_game, variant="primary", width=22)
        self.quit_btn = AnimatedButton(wrap, "Wyjście", self.app.quit_game, variant="error", width=22)
        for button in (self.continue_btn, self.new_btn, self.quit_btn):
            button.pack(pady=5)
        self.hint(wrap, "Mysz albo strzałki wybierają. Enter zatwierdza. Escape wychodzi z gry.").pack(pady=(18, 0))
        self.shortcuts = {"n": self.new_game, "k": self.continue_game}
        self._intro_items = [
            (self.ornament, theme.BLOOD_BRIGHT),
            (self.banner, theme.GOLD),
            (self.sub, theme.MUTED),
            (self.flavor, theme.FG),
        ]
        self._intro()

    def _intro(self) -> None:
        """Kolejne napisy wyłaniają się z ciemności, potem tytuł zaczyna „oddychać”."""
        animator = self.app.animator
        for index, (label, color) in enumerate(self._intro_items):
            label.configure(fg=theme.BG)

            def start(lbl=label, col=color, i=index) -> None:
                animator.tween(
                    ("intro", str(lbl)), 700, lambda p, l=lbl, c=col: l.configure(fg=mix(theme.BG, c, p)), owner=lbl
                )

            self.after(120 + index * 180, start)

        def breathe(phase: float) -> None:
            self.banner.configure(fg=mix(theme.GOLD, theme.GOLD_BRIGHT, pulse(phase)))
            self.ornament.configure(fg=mix(theme.BLOOD, theme.BLOOD_BRIGHT, pulse(phase)))

        self.after(1100, lambda: animator.loop(("breathe", str(self)), 3200, breathe, owner=self.banner))

    def reload(self) -> None:
        self.continue_btn.set_disabled(not self.controllers.character.has_character())

    def initial_focus(self):
        return self.new_btn if self.continue_btn.disabled else self.continue_btn

    def continue_game(self) -> None:
        if not self.controllers.character.has_character():
            self.warn("Nie ma jeszcze kogo prowadzić.")
            return
        from gui.screens.menu import GameMenuScreen

        self.store.refresh()
        self.app.push(GameMenuScreen)

    def new_game(self) -> None:
        if self.controllers.character.has_character():
            ConfirmDialog(
                self.app,
                "Nowa księga wymaże dotychczasową postać, jej ekwipunek i historię.",
                lambda ok: ok and self.app.push(CreateCharacterScreen),
                title="Nowa postać",
                danger=True,
            )
            return
        self.app.push(CreateCharacterScreen)

    def back(self) -> None:
        self.app.quit_game()


class CreateCharacterScreen(Screen):
    title = "Nowa postać"
    shows_status = False
    hints = [("Enter", "Rozpocznij"), ("←→", "Klasa"), ("Tab", "Następne pole"), ("Esc", "Wróć")]

    STAT_MAX = {"strength": 15, "agility": 15, "endurance": 15, "max_health": 130}

    def __init__(self, app) -> None:
        super().__init__(app)
        panel = Panel(self, "Powołanie")
        panel.place(relx=0.5, rely=0.5, anchor="center", relwidth=0.78, relheight=0.94)
        body = panel.body
        body.columnconfigure(0, weight=3, uniform="c")
        body.columnconfigure(1, weight=2, uniform="c")
        bg = theme.SURFACE

        left = tk.Frame(body, bg=bg)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 22))
        self.heading(left, "Nowa postać").pack(anchor="w")
        tk.Label(left, text="Imię łowcy", bg=bg, fg=theme.MUTED, font=self.fonts.small).pack(anchor="w", pady=(14, 2))
        self.name_var = tk.StringVar()
        self.name_var.trace_add("write", self._limit_name)
        self.name_entry = tk.Entry(
            left,
            textvariable=self.name_var,
            bg=theme.BG,
            fg=theme.FG,
            insertbackground=theme.GOLD_BRIGHT,
            relief="flat",
            font=self.fonts.section,
            highlightthickness=2,
            highlightbackground=theme.BORDER,
            highlightcolor=theme.GOLD_BRIGHT,
            selectbackground="#6e3034",
        )
        self.name_entry.pack(fill="x", ipady=6)
        self.name_entry.bind("<Return>", lambda _e: self.create())
        self.name_entry.bind("<Down>", lambda _e: (self.class_row.focus_set(), "break")[1])
        self.counter = tk.Label(left, text="0 / 24", bg=bg, fg=theme.DIM, font=self.fonts.small)
        self.counter.pack(anchor="e")

        tk.Label(left, text="Klasa", bg=bg, fg=theme.MUTED, font=self.fonts.small).pack(anchor="w", pady=(8, 4))
        self.class_row = tk.Frame(
            left, bg=bg, takefocus=1, highlightthickness=2, highlightbackground=bg, highlightcolor=theme.GOLD_BRIGHT
        )
        self.class_row.pack(fill="x")
        self.cards: dict[str, tk.Frame] = {}
        for preset in CLASS_PRESETS.values():
            card = tk.Frame(self.class_row, bg=theme.PANEL, highlightthickness=2, highlightbackground=theme.BORDER, cursor="hand2")
            card.pack(side="left", fill="both", expand=True, padx=4, pady=4)
            title = tk.Label(card, text=preset.label, bg=theme.PANEL, fg=theme.FG, font=self.fonts.section, pady=10)
            title.pack()
            sub = tk.Label(
                card,
                text=f"SIŁ {preset.strength} · ZRĘ {preset.agility} · WYT {preset.endurance}",
                bg=theme.PANEL,
                fg=theme.MUTED,
                font=self.fonts.small,
                pady=(0),
            )
            sub.pack(pady=(0, 10))
            for widget in (card, title, sub):
                widget.bind("<Button-1>", lambda _e, code=preset.code: (self.class_row.focus_set(), self.pick(code)))
                widget.bind("<Double-1>", lambda _e: self.create())
            self.cards[preset.code] = card
        self.class_row.bind("<Left>", lambda _e: (self.cycle(-1), "break")[1])
        self.class_row.bind("<Right>", lambda _e: (self.cycle(1), "break")[1])
        self.class_row.bind("<Return>", lambda _e: self.create())
        bind_arrow_focus(self.class_row, horizontal=False)

        self.description = WrapLabel(left, "", bg=bg, fg=theme.FG, font=self.fonts.body)
        self.description.pack(fill="x", pady=(14, 0))

        actions = tk.Frame(left, bg=bg)
        actions.pack(fill="x", side="bottom", pady=(10, 0))
        self.create_btn = AnimatedButton(actions, "Rozpocznij drogę", self.create, variant="success")
        self.create_btn.pack(side="left")
        AnimatedButton(actions, "Wróć", self.back).pack(side="left", padx=10)

        right = tk.Frame(body, bg=bg)
        right.grid(row=0, column=1, sticky="nsew")
        tk.Label(right, text="Porównanie klasy", bg=bg, fg=theme.GOLD, font=self.fonts.bold).pack(anchor="w", pady=(6, 10))
        self.stat_bars: dict[str, tuple[AnimatedBar, str]] = {}
        for key, label in (
            ("strength", "Siła"),
            ("agility", "Zręczność"),
            ("endurance", "Wytrzymałość"),
            ("max_health", "Zdrowie"),
        ):
            tk.Label(right, text=label, bg=bg, fg=theme.MUTED, font=self.fonts.small).pack(anchor="w")
            bar = AnimatedBar(right, height=22)
            bar.pack(fill="x", pady=(2, 10))
            self.stat_bars[key] = (bar, label)
        self.hint(right, "Szansa wyprawy rośnie ze zręcznością i siłą.\nWytrzymałość dokłada zdrowie i zmniejsza rany.").pack(
            anchor="w", pady=(6, 0)
        )

        self.class_code: str | None = None
        self._show_class(None)

    def initial_focus(self):
        return self.name_entry

    def _limit_name(self, *_args) -> None:
        value = self.name_var.get()
        if len(value) > 24:
            self.name_var.set(value[:24])
            return
        self.counter.configure(text=f"{len(value)} / 24")

    def cycle(self, step: int) -> None:
        codes = list(self.cards)
        if self.class_code not in codes:
            self.pick(codes[0] if step > 0 else codes[-1])
        else:
            self.pick(codes[(codes.index(self.class_code) + step) % len(codes)])

    def pick(self, code: str) -> None:
        if code == self.class_code:
            return
        previous = self.class_code
        self.class_code = code
        animator = self.app.animator
        for key in {previous, code} - {None}:
            card = self.cards[key]
            selected = key == code
            start = card.cget("highlightbackground")
            target = theme.GOLD_BRIGHT if selected else theme.BORDER
            bg_start = card.cget("bg")
            bg_target = theme.BOOST if selected else theme.PANEL

            def step(p: float, c=card, s=start, t=target, bs=bg_start, bt=bg_target) -> None:
                c.configure(highlightbackground=mix(s, t, p))
                color = mix(bs, bt, p)
                c.configure(bg=color)
                for child in c.winfo_children():
                    child.configure(bg=color)

            animator.tween(("card", str(card)), 220, step, owner=card)
        self._show_class(code)

    def _show_class(self, code: str | None) -> None:
        # Opis pochodzi z kontrolera, tak jak w wersji tekstowej.
        self.description.set_text(self.controllers.character.class_description(code or ""))
        preset = CLASS_PRESETS.get(code or "")
        for key, (bar, _label) in self.stat_bars.items():
            value = getattr(preset, key) if preset else 0
            bar.set(value, self.STAT_MAX[key], theme.GOLD if key != "max_health" else theme.SUCCESS, str(value) if preset else "")

    def create(self) -> None:
        if self.class_code is None:
            self.warn("Wybierz klasę.")
            flash_widget(self.class_row, theme.BLOOD_BRIGHT, prop="highlightbackground")
            return
        result = self.controllers.character.create(self.name_var.get(), self.class_code)
        self.tell(result)
        if not result.ok:
            flash_widget(self.name_entry, theme.BLOOD_BRIGHT, prop="highlightbackground")
            self.name_entry.focus_set()
            return
        from gui.screens.menu import GameMenuScreen

        self.store.refresh()
        self.app.switch(GameMenuScreen)

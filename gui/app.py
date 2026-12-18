"""Okno aplikacji: stos ekranów, przejścia, pasek stanu, stopka ze skrótami.

Ta klasa jest odpowiednikiem ``views/app.py``. Dostaje te same kontrolery
z ``bootstrap.py`` i nie wie nic o bazie danych.
"""

from __future__ import annotations

import sys
import tkinter as tk

from bootstrap import Controllers
from gui import theme
from gui.anim import Animator, ease_in_out_cubic
from gui.screens.base import Screen
from gui.status_panel import StatusPanel
from gui.store import GameStore
from gui.toast import ToastManager

TRANSITION_MS = 300


def _enable_dpi_awareness() -> None:
    """Na Windowsie ostry tekst zamiast rozmytego skalowania bitmapy."""
    if sys.platform != "win32":
        return
    try:
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass


class GuiApp(tk.Tk):
    """Graficzna księga łowcy potworów."""

    def __init__(self, controllers: Controllers, *, animations: bool = True) -> None:
        _enable_dpi_awareness()
        super().__init__(className="LootMaster")
        self.controllers = controllers
        self.title("LootMaster — Księga łowcy potworów")
        self.scale = max(1.0, self.winfo_fpixels("1i") / 96)
        s = self.scale
        self.geometry(f"{round(1240 * s)}x{round(800 * s)}")
        self.minsize(round(1080 * s), round(700 * s))
        self.fonts = theme.Fonts(self)
        theme.apply_ttk_style(self, self.fonts, scale=s)
        self.animator = Animator(self)
        self.animator.enabled = animations
        self.store = GameStore(controllers)
        self.modals: list = []
        self.stack: list[Screen] = []
        self._transitioning = False

        self._build_chrome()
        self.toasts = ToastManager(self)
        self.store.refresh()

        self.protocol("WM_DELETE_WINDOW", self.quit_game)
        self.bind_all("<Escape>", self._on_escape, add="+")
        self.bind_all("<KeyPress>", self._on_key, add="+")
        # okna modalne podążają za przesuwanym i zmienianym oknem
        self.bind("<Configure>", lambda e: e.widget is self and [m.follow() for m in self.modals], add="+")
        self.bind("<Unmap>", lambda e: e.widget is self and [m.withdraw() or m.shade.withdraw() for m in self.modals])
        self.bind("<Map>", lambda e: e.widget is self and [(m.shade.deiconify(), m.deiconify(), m.raise_above()) for m in self.modals])
        # klik albo aktywacja okna głównego nie może schować okna dialogowego pod spód
        self.bind("<FocusIn>", lambda e: [m.raise_above() for m in self.modals], add="+")
        self.bind("<ButtonPress>", lambda e: [m.raise_above() for m in self.modals], add="+")

        from gui.screens.title import TitleScreen

        self.push(TitleScreen, animate=False)

    # ------------------------------------------------------------------ układ okna
    def _build_chrome(self) -> None:
        header = tk.Frame(self, bg=theme.BG)
        header.pack(fill="x", padx=24, pady=(14, 6))
        tk.Label(header, text="†", bg=theme.BG, fg=theme.BLOOD_BRIGHT, font=self.fonts.section).pack(side="left")
        tk.Label(header, text=" LOOTMASTER", bg=theme.BG, fg=theme.GOLD, font=self.fonts.section).pack(side="left")
        self.crumbs = tk.Label(header, text="", bg=theme.BG, fg=theme.MUTED, font=self.fonts.body)
        self.crumbs.pack(side="left", padx=(16, 0))

        self.status_slot = tk.Frame(self, bg=theme.BG)
        self.status_slot.pack(fill="x", padx=24)
        self.status = StatusPanel(self.status_slot, self.store)
        self._status_visible = False

        self.footer = tk.Frame(self, bg=theme.SURFACE, highlightthickness=1, highlightbackground=theme.BORDER)
        self.footer.pack(side="bottom", fill="x")
        self._footer_hints: list[tuple[str, str]] | None = None

        self.content = tk.Frame(self, bg=theme.BG)
        self.content.pack(fill="both", expand=True, padx=24, pady=(12, 14))

    def _set_status_visible(self, visible: bool) -> None:
        if visible == self._status_visible:
            return
        self._status_visible = visible
        if visible:
            self.status.pack(fill="x")
        else:
            self.status.pack_forget()

    def _set_footer(self, hints: list[tuple[str, str]]) -> None:
        if hints == self._footer_hints:
            return
        self._footer_hints = hints
        for child in self.footer.winfo_children():
            child.destroy()
        for key, description in hints:
            tk.Label(
                self.footer, text=f" {key} ", bg=theme.BOOST, fg=theme.GOLD, font=self.fonts.small
            ).pack(side="left", padx=(12, 4), pady=6)
            tk.Label(self.footer, text=description, bg=theme.SURFACE, fg=theme.MUTED, font=self.fonts.small).pack(
                side="left"
            )
        tk.Label(
            self.footer,
            text="Mysz: klik i dwuklik  ·  Tab / strzałki: fokus",
            bg=theme.SURFACE,
            fg=theme.DIM,
            font=self.fonts.small,
        ).pack(side="right", padx=12)

    def _update_crumbs(self) -> None:
        names = [s.title for s in self.stack if s.title]
        self.crumbs.configure(text="  ›  ".join(names))

    # ------------------------------------------------------------------ stos ekranów
    @property
    def screen(self) -> Screen | None:
        return self.stack[-1] if self.stack else None

    def push(self, screen_cls: type[Screen], *, animate: bool = True) -> Screen:
        old = self.screen
        new = screen_cls(self)
        if old is not None:
            old.on_hide()
        self.stack.append(new)
        self._enter(new, old, direction=1, animate=animate, destroy_old=False)
        return new

    def pop(self) -> None:
        if len(self.stack) <= 1 or self._transitioning:
            return
        old = self.stack.pop()
        old.on_hide()
        self._enter(self.stack[-1], old, direction=-1, animate=True, destroy_old=True)

    def switch(self, screen_cls: type[Screen]) -> Screen:
        """Zastępuje bieżący ekran (np. po utworzeniu postaci)."""
        old = self.stack.pop() if self.stack else None
        if old is not None:
            old.on_hide()
        new = screen_cls(self)
        self.stack.append(new)
        self._enter(new, old, direction=1, animate=True, destroy_old=True)
        return new

    def pop_to_root(self) -> None:
        while len(self.stack) > 2:
            self.stack.pop().destroy()
        self.pop()

    def _enter(self, new: Screen, old: Screen | None, *, direction: int, animate: bool, destroy_old: bool) -> None:
        self._set_status_visible(new.shows_status and self.store.snapshot.exists)
        self._set_footer(new.hints)
        self._update_crumbs()
        new.on_show()
        width = max(1, self.content.winfo_width())
        if not animate or old is None or not self.animator.enabled:
            new.place(x=0, y=0, relwidth=1, relheight=1)
            if old is not None:
                old.destroy() if destroy_old else old.place_forget()
            new.restore_focus()
            return

        self._transitioning = True
        distance = min(260, width // 4)
        new.place(x=direction * distance, y=0, relwidth=1, relheight=1)
        new.lift()

        def step(p: float) -> None:
            new.place_configure(x=round(direction * distance * (1 - p)))
            old.place_configure(x=round(-direction * distance * 0.5 * p))

        def done() -> None:
            self._transitioning = False
            old.destroy() if destroy_old else old.place_forget()
            new.place_configure(x=0)
            new.restore_focus()

        self.animator.tween("screen", TRANSITION_MS, step, easing=ease_in_out_cubic, on_done=done)
        # fokus od razu na nowy ekran, żeby klawiatura nie trafiała w stary
        new.restore_focus()

    # ------------------------------------------------------------------ klawisze globalne
    def _on_escape(self, _event: tk.Event) -> str:
        if self.modals:
            self.modals[-1].cancel()
        elif self.screen is not None and not self._transitioning:
            self.screen.back()
        return "break"

    def _on_key(self, event: tk.Event) -> None:
        if self.modals or self.screen is None or self._transitioning:
            return
        focus = self.focus_get()
        typing = isinstance(focus, (tk.Entry,))
        keysym = event.keysym
        if typing and not keysym.startswith("F"):
            return
        action = self.screen.shortcuts.get(keysym.lower()) or self.screen.shortcuts.get(keysym)
        if action is not None:
            action()

    # ------------------------------------------------------------------ usługi dla ekranów
    def toast(self, message: str, severity: str = "information") -> None:
        self.toasts.show(message, severity)

    def refresh_status_visibility(self) -> None:
        if self.screen is not None:
            self._set_status_visible(self.screen.shows_status and self.store.snapshot.exists)

    def destroy(self) -> None:
        self.animator.stop()
        super().destroy()

    def quit_game(self) -> None:
        if self.store.snapshot.exists:
            self.controllers.character.save()
        self.destroy()

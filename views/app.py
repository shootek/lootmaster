"""Aplikacja Textual. Składa ekrany i nie zna bazy danych."""

from __future__ import annotations

import sys

from textual.app import App
from textual.binding import Binding
from textual.driver import Driver
from textual.theme import Theme
from textual.widgets import Input

from bootstrap import Controllers
from views.main_menu import TitleScreen

ASH_THEME = Theme(
    name="ash-and-blood",
    primary="#8c3a3a",
    secondary="#6e4a32",
    warning="#c6a15a",
    error="#a33b3b",
    success="#7d9a62",
    accent="#c6a15a",
    foreground="#e7d7c3",
    background="#140e10",
    surface="#1c1416",
    panel="#2a1c1f",
    boost="#3a2428",
    dark=True,
    variables={
        "block-cursor-background": "#e0b15a",
        "block-cursor-foreground": "#1a1008",
        "block-cursor-text-style": "bold",
        "footer-key-foreground": "#c6a15a",
        "footer-description-foreground": "#a89888",
        "button-color-foreground": "#f3e6d4",
        "button-focus-text-style": "bold",
        "input-selection-background": "#6e3034",
    },
)


class LootMasterApp(App):
    """Tekstowa księga łowcy potworów."""

    TITLE = "LootMaster"
    SUB_TITLE = "Księga łowcy potworów"
    CSS_PATH = "styles.tcss"
    ENABLE_COMMAND_PALETTE = False
    # Escape ma wracać, a nie zwijać powiększony widget.
    ESCAPE_TO_MINIMIZE = False
    BINDINGS = [
        Binding("up", "focus_previous", show=False),
        Binding("down", "focus_next", show=False),
        Binding("left", "focus_previous", show=False),
        Binding("right", "focus_next", show=False),
        Binding("tab", "ignore_key", show=False, priority=True),
        Binding("shift+tab", "ignore_key", show=False, priority=True),
        # Priorytet, żeby Escape doszedł także wtedy, gdy fokus jest na tabeli, przycisku albo polu.
        # ctrl+left_square_brace to ta sama fizyczna klawisz co Escape w części terminali.
        Binding(
            "escape,shift+escape,ctrl+left_square_brace",
            "go_back",
            show=False,
            priority=True,
        ),
        # Część terminali Windows dokleja do Escape kolejny bajt i Textual oddaje wtedy daszek.
        Binding("circumflex_accent", "misread_escape", show=False, priority=True),
    ]

    def action_ignore_key(self) -> None:
        """Tab nic nie robi. Cała nawigacja idzie strzałkami."""
        return

    def action_misread_escape(self) -> None:
        """Daszek w polu imienia zostaje znakiem. Wszędzie indziej działa jak Escape."""
        focused = self.focused
        if isinstance(focused, Input):
            focused.insert_text_at_cursor("^")
            return
        self.action_go_back()

    def action_go_back(self) -> None:
        """Jeden krok wstecz: zamyka okno, a na zwykłym ekranie woła jego powrót."""
        screen = self.screen
        if screen.is_modal:
            close = getattr(screen, "action_cancel", None) or getattr(screen, "action_close", None)
            if close is not None:
                close()
                return
        back = getattr(screen, "action_back", None)
        if back is not None:
            back()

    def get_driver_class(self) -> type[Driver]:
        """Na Windowsie zostajemy na zwykłym ekranie, żeby Escape docierał."""
        if sys.platform == "win32":
            from views.console_driver import PrimaryBufferWindowsDriver

            return PrimaryBufferWindowsDriver
        return super().get_driver_class()

    def __init__(self, controllers: Controllers) -> None:
        super().__init__()
        self.controllers = controllers

    def on_mount(self) -> None:
        self.register_theme(ASH_THEME)
        self.theme = "ash-and-blood"
        self.push_screen(TitleScreen())

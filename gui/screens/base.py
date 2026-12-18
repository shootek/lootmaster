"""Podstawa ekranów graficznych: cykl życia, komunikaty i skróty."""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from typing import TYPE_CHECKING

from controllers.common import ActionResult
from gui import theme

if TYPE_CHECKING:
    from gui.app import GuiApp


class Screen(tk.Frame):
    """Ekran trzymany na stosie, jak ``Screen`` w Textual.

    ``on_show`` woła się przy każdym pokazaniu (także po powrocie z ekranu
    wyżej). Ekrany odświeżają wtedy dane, ale tabele i etykiety zmieniają
    się tylko tam, gdzie dane faktycznie są inne.
    """

    title = ""
    shows_status = True
    # (klawisz pokazywany w stopce, opis)
    hints: list[tuple[str, str]] = [("Esc", "Wróć")]

    def __init__(self, app: "GuiApp") -> None:
        super().__init__(app.content, bg=theme.BG)
        self.app = app
        self.controllers = app.controllers
        self.store = app.store
        self.fonts = app.fonts
        self.shortcuts: dict[str, Callable[[], None]] = {}
        self._last_focus: tk.Misc | None = None

    # cykl życia
    def on_show(self) -> None:
        self.reload()

    def on_hide(self) -> None:
        focus = self.focus_get()
        if focus is not None and str(focus).startswith(str(self)):
            self._last_focus = focus

    def reload(self) -> None:
        """Odczyt danych z kontrolerów. Domyślnie nic."""

    def initial_focus(self) -> tk.Misc | None:
        return None

    def restore_focus(self) -> None:
        target = self._last_focus
        try:
            if target is not None and target.winfo_exists() and target.winfo_viewable():
                target.focus_set()
                return
        except tk.TclError:
            pass
        target = self.initial_focus()
        if target is not None:
            if hasattr(target, "focus_table"):
                target.focus_table()
            else:
                target.focus_set()

    def back(self) -> None:
        self.app.pop()

    # komunikaty
    def tell(self, result: ActionResult) -> None:
        self.app.toast(result.message, "information" if result.ok else "error")

    def warn(self, message: str) -> None:
        self.app.toast(message, "warning")

    def act(self, result: ActionResult) -> ActionResult:
        """Po akcji: komunikat, odświeżenie stanu postaci i danych ekranu."""
        self.tell(result)
        self.store.refresh()
        self.reload()
        return result

    def character_id(self) -> int | None:
        character_id = self.store.character_id()
        if character_id is None:
            self.app.toast("Najpierw utwórz postać.", "error")
        return character_id

    # pomocnicze
    def heading(self, parent: tk.Misc, text: str) -> tk.Label:
        return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=theme.GOLD_BRIGHT, font=self.fonts.title)

    def hint(self, parent: tk.Misc, text: str) -> tk.Label:
        return tk.Label(parent, text=text, bg=parent.cget("bg"), fg=theme.DIM, font=self.fonts.small)

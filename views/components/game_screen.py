"""Wspólna nawigacja ekranów gry."""

from __future__ import annotations

from textual.binding import Binding
from textual.screen import Screen

from controllers.common import ActionResult
from views.components.status_panel import StatusPanel


class GameScreen(Screen):
    """Ekran z powrotem klawiszem Escape. Strzałki obsługuje aplikacja."""

    ESCAPE_TO_MINIMIZE = False
    BINDINGS = [
        Binding("escape", "back", "Wróć"),
    ]

    def action_back(self) -> None:
        if len(self.app.screen_stack) > 1:
            self.app.pop_screen()

    def refresh_status(self) -> None:
        self.query_one(StatusPanel).show_profile(self.app.controllers.character.profile())

    def tell(self, result: ActionResult) -> None:
        self.notify(
            result.message,
            severity="information" if result.ok else "error",
            markup=False,
            timeout=5,
        )

    def character_id(self) -> int | None:
        character = self.app.controllers.character.active()
        if character is None or character.id is None:
            self.notify("Najpierw utwórz postać.", severity="error", markup=False)
            return None
        return character.id

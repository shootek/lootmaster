"""Bilans wypraw, osiągnięcia, eksport i kopia bazy."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Footer, Header, Static

from views.components.game_screen import GameScreen
from views.components.status_panel import StatusPanel


class StatsScreen(GameScreen):
    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        yield StatusPanel("stats")
        with Horizontal(id="stats-body"):
            with Vertical(classes="panel", id="stats-sheet"):
                yield Static("", id="stats-text", markup=False)
            with Vertical(classes="panel", id="stats-deeds"):
                yield Static("", id="stats-achievements", markup=False)
                yield Button("Eksport karty do JSON", id="stats-export", variant="primary")
                yield Button("Kopia zapasowa bazy", id="stats-backup")
                yield Button("Wróć", id="stats-back")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#stats-sheet").border_title = "Bilans"
        self.query_one("#stats-deeds").border_title = "Osiągnięcia"
        self.reload()
        self.query_one("#stats-export", Button).focus()

    def on_screen_resume(self) -> None:
        self.reload()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "stats-export":
            self.tell(self.app.controllers.character.export_stats())
        elif event.button.id == "stats-backup":
            self.tell(self.app.controllers.character.backup())
        elif event.button.id == "stats-back":
            self.action_back()

    def reload(self) -> None:
        self.refresh_status()
        profile = self.app.controllers.character.profile()
        stats = self.app.controllers.character.statistics()
        if profile is None or stats is None:
            self.query_one("#stats-text", Static).update("Brak postaci.")
            self.query_one("#stats-achievements", Static).update("")
            return
        hardest = stats.highest_success_difficulty or "brak"
        self.query_one("#stats-text", Static).update(
            "\n".join(
                [
                    f"Wyprawy:     {stats.completed}",
                    f"Zwycięstwa:  {stats.successes}",
                    f"Porażki:     {stats.failures}",
                    f"Złoto z wypraw: {stats.total_gold}",
                    f"Doświadczenie z wypraw: {stats.total_xp}",
                    f"Zdobyte poziomy: {profile.character.level - 1}",
                    f"Najtrudniejszy sukces: {hardest}",
                    "",
                    "Liczby biorą się z historii w bazie, nie z bieżącej sesji.",
                ]
            )
        )
        lines = []
        for achievement in self.app.controllers.character.achievement_list():
            mark = "●" if achievement.unlocked else "○"
            lines.append(f"{mark}  {achievement.name}")
            lines.append(f"    {achievement.description}")
        self.query_one("#stats-achievements", Static).update("\n".join(lines) or "Brak osiągnięć w katalogu.")

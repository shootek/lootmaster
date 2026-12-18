"""Historia wypraw, transakcji i zbiorcze statystyki."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Button, DataTable, Footer, Header, Static, TabbedContent, TabPane

from views.components.navigation import Sheet

from views.components.game_screen import GameScreen
from views.components.status_panel import StatusPanel
from views.formatting import TRANSACTION_LABELS


class HistoryScreen(GameScreen):
    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        yield StatusPanel("history")
        with TabbedContent(id="history-tabs"):
            with TabPane("Wyprawy", id="history-exp-tab"):
                yield Sheet(id="history-exp", cursor_type="row", zebra_stripes=True, classes="sheet")
            with TabPane("Handel", id="history-tx-tab"):
                yield Sheet(id="history-tx", cursor_type="row", zebra_stripes=True, classes="sheet")
            with TabPane("Statystyki", id="history-stats-tab"):
                with Vertical(classes="panel", id="history-stats-panel"):
                    yield Static("", id="history-stats", markup=False)
        yield Button("Wróć", id="history-back")
        yield Footer()

    def on_mount(self) -> None:
        expeditions = self.query_one("#history-exp", Sheet)
        transactions = self.query_one("#history-tx", Sheet)
        expeditions.add_columns("Data", "Zlecenie", "Wynik", "Szansa", "Złoto", "XP", "Rana", "Łup")
        transactions.add_columns("Data", "Rodzaj", "Przedmiot", "Sztuk", "Cena", "Suma")
        self.query_one("#history-stats-panel").border_title = "Bilans"
        self.reload()

    def on_screen_resume(self) -> None:
        self.reload()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "history-back":
            self.action_back()

    def reload(self) -> None:
        self.refresh_status()
        character_id = self.character_id()
        expeditions = self.query_one("#history-exp", Sheet)
        transactions = self.query_one("#history-tx", Sheet)
        expeditions.clear()
        transactions.clear()
        if character_id is None:
            self.query_one("#history-stats", Static).update("Brak postaci.")
            return

        for record in self.app.controllers.expedition.history(character_id):
            expeditions.add_row(
                record.created_at,
                record.quest_name,
                "sukces" if record.success else "porażka",
                f"{record.success_chance}%",
                str(record.gold_gained),
                str(record.xp_gained),
                str(record.health_lost),
                record.reward_item_name or "—",
            )
        for record in self.app.controllers.shop.transactions(character_id):
            transactions.add_row(
                record.created_at,
                TRANSACTION_LABELS.get(record.transaction_type, record.transaction_type),
                record.item_name,
                str(record.quantity),
                str(record.unit_price),
                str(record.total_price),
            )

        stats = self.app.controllers.expedition.statistics(character_id)
        self.query_one("#history-stats", Static).update(
            "\n".join(
                [
                    f"Ukończone wyprawy: {stats.completed}",
                    f"Sukcesy:           {stats.successes}",
                    f"Porażki:           {stats.failures}",
                    f"Zdobyte złoto:     {stats.total_gold}",
                    f"Zdobyte doświadczenie: {stats.total_xp}",
                    f"Najtrudniejszy sukces: {stats.highest_success_difficulty or '—'}",
                    f"Zdobyte poziomy: {self._levels()}",
                    "",
                    "Złoto i doświadczenie liczą tylko wyprawy.",
                    "Handel jest w osobnej zakładce.",
                ]
            )
        )

    def _levels(self) -> int:
        profile = self.app.controllers.character.profile()
        if profile is None:
            return 0
        return profile.character.level - 1

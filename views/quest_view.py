"""Tablica zleceń i wyprawa."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, DataTable, Footer, Header, Static

from views.components.navigation import Sheet

from models.expedition_result import ExpeditionResult
from views.components.dialogs import ConfirmScreen, OutcomeScreen
from views.components.game_screen import GameScreen
from views.components.status_panel import StatusPanel


class QuestScreen(GameScreen):
    def __init__(self) -> None:
        super().__init__()
        self.selected_quest_id: int | None = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        yield StatusPanel("quest")
        with Horizontal(id="quest-body"):
            yield Sheet(id="quest-table", cursor_type="row", zebra_stripes=True, classes="sheet")
            with Vertical(classes="panel", id="quest-card"):
                yield Static("Wybierz zlecenie z tablicy.", id="quest-detail", markup=False)
                yield Button("Podejmij wyprawę", id="quest-embark", variant="error")
                yield Button("Odpocznij", id="quest-rest", variant="success")
                yield Button("Wróć", id="quest-back")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#quest-table", Sheet)
        table.add_columns("Zlecenie", "Trudność", "Poziom", "Złoto", "XP")
        self.query_one("#quest-card").border_title = "Zlecenie"
        self.reload()
        table.focus()

    def on_screen_resume(self) -> None:
        self.reload()

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        if event.data_table.id == "quest-table" and event.row_key.value is not None:
            self.selected_quest_id = int(event.row_key.value)
            self._show_selected()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "quest-embark":
            self.action_embark()
        elif event.button.id == "quest-rest":
            self.action_rest()
        elif event.button.id == "quest-back":
            self.action_back()

    def reload(self) -> None:
        self.refresh_status()
        table = self.query_one("#quest-table", Sheet)
        previous = self.selected_quest_id
        table.clear()
        quests = self.app.controllers.expedition.quests()
        for quest in quests:
            if quest.id is None:
                continue
            table.add_row(
                quest.name,
                str(quest.difficulty),
                str(quest.required_level),
                str(quest.gold_reward),
                str(quest.xp_reward),
                key=str(quest.id),
            )
        if previous is not None and any(quest.id == previous for quest in quests):
            self.selected_quest_id = previous
        elif quests and quests[0].id is not None:
            self.selected_quest_id = quests[0].id
        else:
            self.selected_quest_id = None
        self._show_selected()

    def action_embark(self) -> None:
        if self.selected_quest_id is None:
            self.notify("Wybierz zlecenie.", severity="warning", markup=False)
            return
        character_id = self.character_id()
        if character_id is None:
            return
        preview = self.app.controllers.expedition.preview(character_id, self.selected_quest_id)
        if preview.blocked_reason:
            self.notify(preview.blocked_reason, severity="error", markup=False)
            return
        self.app.push_screen(
            ConfirmScreen(
                f"Ruszyć na zlecenie „{preview.quest.name}”?\nSzansa powodzenia: {preview.chance}%.",
                title="Wyprawa",
                danger=True,
            ),
            self._embark,
        )

    def _embark(self, confirmed: bool | None) -> None:
        if not confirmed or self.selected_quest_id is None:
            return
        character_id = self.character_id()
        if character_id is None:
            return
        result = self.app.controllers.expedition.embark(character_id, self.selected_quest_id)
        self.reload()
        if not result.ok or not isinstance(result.payload, ExpeditionResult):
            self.tell(result)
            return
        self.app.push_screen(OutcomeScreen(result.payload, result.message))

    def action_rest(self) -> None:
        result = self.app.controllers.character.rest()
        self.tell(result)
        self.reload()

    def _show_selected(self) -> None:
        detail = self.query_one("#quest-detail", Static)
        character_id = self.character_id()
        if character_id is None or self.selected_quest_id is None:
            detail.update("Wybierz zlecenie z tablicy.")
            return
        preview = self.app.controllers.expedition.preview(character_id, self.selected_quest_id)
        quest = preview.quest
        chance = f"{preview.chance}%" if preview.chance is not None else "—"
        reason = preview.blocked_reason or "Możesz wyruszyć."
        detail.update(
            "\n".join(
                [
                    quest.name,
                    "",
                    quest.description,
                    "",
                    f"Trudność: {quest.difficulty}",
                    f"Wymagany poziom: {quest.required_level}",
                    f"Nagroda: {quest.gold_reward} złota, {quest.xp_reward} XP",
                    f"Szansa powodzenia: {chance}",
                    "",
                    reason,
                ]
            )
        )

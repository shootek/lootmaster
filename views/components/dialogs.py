"""Okna potwierdzenia, szczegółów przedmiotu i wyniku wyprawy."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.binding import Binding
from textual.containers import Horizontal, Vertical
from textual.screen import ModalScreen
from textual.widgets import Button, Static

from models.expedition_result import ExpeditionResult
from models.item import Item
from views.formatting import item_sheet


_ARROWS = [
    Binding("up", "app.focus_previous", show=False),
    Binding("down", "app.focus_next", show=False),
    Binding("left", "app.focus_previous", show=False),
    Binding("right", "app.focus_next", show=False),
]


class ConfirmScreen(ModalScreen[bool]):
    """Pyta o potwierdzenie. Escape i „Nie” zwracają fałsz."""

    BINDINGS = [Binding("escape", "cancel", "Anuluj"), *_ARROWS]

    def __init__(self, message: str, *, title: str = "Potwierdzenie", danger: bool = False) -> None:
        super().__init__()
        self.message = message
        self.dialog_title = title
        self.danger = danger

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog", id="confirm-dialog"):
            yield Static(self.message, id="confirm-text", markup=False)
            with Horizontal(classes="dialog-actions"):
                yield Button("Tak", id="confirm-yes", variant="error" if self.danger else "success")
                yield Button("Nie", id="confirm-no")

    def on_mount(self) -> None:
        dialog = self.query_one("#confirm-dialog")
        dialog.border_title = self.dialog_title
        target = "#confirm-no" if self.danger else "#confirm-yes"
        self.query_one(target, Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        self.dismiss(event.button.id == "confirm-yes")

    def action_cancel(self) -> None:
        self.dismiss(False)


class ItemDetailScreen(ModalScreen[None]):
    BINDINGS = [Binding("escape", "close", "Zamknij"), *_ARROWS]

    def __init__(self, item: Item, *, quantity: int | None = None, equipped: bool = False) -> None:
        super().__init__()
        self.item = item
        self.quantity = quantity
        self.equipped = equipped

    def compose(self) -> ComposeResult:
        with Vertical(classes="dialog", id="detail-dialog"):
            yield Static(
                item_sheet(self.item, quantity=self.quantity, equipped=self.equipped),
                id="detail-text",
                markup=False,
            )
            with Horizontal(classes="dialog-actions"):
                yield Button("Zamknij", id="detail-close")

    def on_mount(self) -> None:
        self.query_one("#detail-dialog").border_title = self.item.name
        self.query_one("#detail-close", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "detail-close":
            self.dismiss(None)

    def action_close(self) -> None:
        self.dismiss(None)


class OutcomeScreen(ModalScreen[None]):
    BINDINGS = [
        Binding("escape", "close", "Zamknij"),
        Binding("enter", "close", "Zamknij", show=False),
        *_ARROWS,
    ]

    def __init__(self, result: ExpeditionResult, message: str) -> None:
        super().__init__()
        self.result = result
        self.message = message

    def compose(self) -> ComposeResult:
        result = self.result
        verdict = "Sukces" if result.success else "Porażka"
        body = "\n".join(
            [
                "Zlecenie przyjęte. Obyś wrócił z tej wyprawy.",
                "",
                self.message,
                "",
                f"Zlecenie: {result.quest_name}",
                f"Wynik: {verdict}",
                f"Szansa: {result.success_chance}%    Rzut: {result.roll}",
                f"Złoto: {result.gold_gained}    Doświadczenie: {result.xp_gained}",
                f"Utracone zdrowie: {result.health_lost}",
                f"Łup: {result.reward_item_name or 'brak'}",
                f"Poziom: {result.new_level}    Zdrowie: {result.current_health}/{result.max_health}",
            ]
        )
        with Vertical(classes="dialog", id="outcome-dialog"):
            yield Static(body, id="outcome-text", markup=False)
            with Horizontal(classes="dialog-actions"):
                yield Button("Zamknij", id="outcome-close", variant="primary")

    def on_mount(self) -> None:
        title = "Zwycięstwo" if self.result.success else "Rana"
        self.query_one("#outcome-dialog").border_title = title
        self.query_one("#outcome-close", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "outcome-close":
            self.dismiss(None)

    def action_close(self) -> None:
        self.dismiss(None)

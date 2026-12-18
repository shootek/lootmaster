"""Ekwipunek: filtr, sortowanie, wyposażenie i mikstury."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Button, DataTable, Footer, Header, Static

from views.components.navigation import Choice, Sheet

from models.inventory import InventoryEntry
from models.item import SLOT_FOR_CATEGORY
from views.components.dialogs import ItemDetailScreen
from views.components.game_screen import GameScreen
from views.components.status_panel import StatusPanel
from views.formatting import category_label, rarity_label, rarity_text


class InventoryScreen(GameScreen):
    def __init__(self) -> None:
        super().__init__()
        self.selected_item_id: int | None = None
        self.entries: dict[int, InventoryEntry] = {}
        self._ready = False

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        yield StatusPanel("inventory")
        with Horizontal(classes="filters"):
            yield Choice(
                [
                    ("Wszystkie", "ALL"),
                    ("Broń", "BRON"),
                    ("Zbroja", "ZBROJA"),
                    ("Hełmy", "HELM"),
                    ("Akcesoria", "AKCESORIUM"),
                    ("Mikstury", "MIKSTURA"),
                    ("Materiały", "MATERIAL"),
                ],
                value="ALL",
                allow_blank=False,
                id="inventory-category",
                compact=True,
            )
            yield Choice(
                [("Nazwa", "name"), ("Cena", "price")],
                value="name",
                allow_blank=False,
                id="inventory-sort",
                compact=True,
            )
        yield Sheet(id="inventory-table", cursor_type="row", zebra_stripes=True, classes="sheet")
        yield Static("", id="inventory-empty", classes="hint", markup=False)
        yield Static(
            "Lewo i prawo zmieniają filtr. Góra i dół idą po liście, a na jej końcu schodzą do przycisków.",
            classes="hint",
        )
        with Horizontal(classes="actions"):
            yield Button("Szczegóły", id="inventory-details")
            yield Button("Wyposaż", id="inventory-equip", variant="primary")
            yield Button("Zdejmij", id="inventory-unequip")
            yield Button("Użyj mikstury", id="inventory-use", variant="success")
            yield Button("Wróć", id="inventory-back")
        yield Footer()

    def on_mount(self) -> None:
        table = self.query_one("#inventory-table", Sheet)
        table.add_columns("Nazwa", "Kategoria", "Rzadkość", "Ilość", "Cena", "Założone")
        self._ready = True
        self.reload()
        table.focus()

    def on_screen_resume(self) -> None:
        self.reload()

    def on_select_changed(self, event: Choice.Changed) -> None:
        if self._ready and event.select.id in {"inventory-category", "inventory-sort"}:
            self.reload()

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        if event.data_table.id == "inventory-table" and event.row_key.value is not None:
            self.selected_item_id = int(event.row_key.value)

    def on_button_pressed(self, event: Button.Pressed) -> None:
        actions = {
            "inventory-details": self.action_details,
            "inventory-equip": self.action_equip,
            "inventory-unequip": self._unequip_selected,
            "inventory-use": self.action_use,
            "inventory-back": self.action_back,
        }
        action = actions.get(event.button.id or "")
        if action is not None:
            action()

    def reload(self) -> None:
        self.refresh_status()
        character_id = self.character_id()
        table = self.query_one("#inventory-table", Sheet)
        empty = self.query_one("#inventory-empty", Static)
        table.clear()
        self.entries.clear()
        self.selected_item_id = None
        if character_id is None:
            empty.update("Brak postaci.")
            return

        category = self.query_one("#inventory-category", Choice).value
        sort_by = str(self.query_one("#inventory-sort", Choice).value)
        category_filter = None if category == "ALL" else str(category)
        entries = self.app.controllers.inventory.list_items(
            character_id,
            category=category_filter,
            sort_by=sort_by,
        )
        for entry in entries:
            item = entry.item
            if item.id is None:
                continue
            self.entries[item.id] = entry
            table.add_row(
                rarity_text(item.name, item.rarity),
                category_label(item.category),
                rarity_text(rarity_label(item.rarity), item.rarity),
                str(entry.quantity),
                str(item.price),
                "tak" if entry.equipped else "—",
                key=str(item.id),
            )
        if entries and entries[0].item.id is not None:
            self.selected_item_id = entries[0].item.id
            empty.update("")
        else:
            empty.update("Sakwa jest pusta. W karczmie kupisz stal, a w lesie znajdziesz resztki.")

    def action_details(self) -> None:
        entry = self._selected()
        if entry is None:
            self.notify("Wybierz przedmiot.", severity="warning", markup=False)
            return
        self.app.push_screen(
            ItemDetailScreen(entry.item, quantity=entry.quantity, equipped=entry.equipped)
        )

    def action_equip(self) -> None:
        character_id = self.character_id()
        entry = self._selected()
        if character_id is None or entry is None or entry.item.id is None:
            self.notify("Wybierz przedmiot.", severity="warning", markup=False)
            return
        result = self.app.controllers.inventory.equip(character_id, entry.item.id)
        self.tell(result)
        self.reload()

    def action_use(self) -> None:
        character_id = self.character_id()
        entry = self._selected()
        if character_id is None or entry is None or entry.item.id is None:
            self.notify("Wybierz miksturę.", severity="warning", markup=False)
            return
        result = self.app.controllers.inventory.use_potion(character_id, entry.item.id)
        self.tell(result)
        self.reload()

    def _unequip_selected(self) -> None:
        character_id = self.character_id()
        entry = self._selected()
        if character_id is None or entry is None:
            self.notify("Wybierz założony przedmiot.", severity="warning", markup=False)
            return
        slot = SLOT_FOR_CATEGORY.get(entry.item.category)
        if slot is None or not entry.equipped:
            self.notify("Ten przedmiot nie jest założony.", severity="warning", markup=False)
            return
        result = self.app.controllers.inventory.unequip(character_id, slot)
        self.tell(result)
        self.reload()

    def _selected(self) -> InventoryEntry | None:
        if self.selected_item_id is None:
            return None
        return self.entries.get(self.selected_item_id)

"""Sklep: kupno, sprzedaż i stan złota."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal
from textual.widgets import Button, DataTable, Footer, Header, Static, TabbedContent, TabPane

from views.components.navigation import Sheet

from models.item import Item
from views.components.dialogs import ConfirmScreen, ItemDetailScreen
from views.components.game_screen import GameScreen
from views.components.status_panel import StatusPanel
from views.formatting import category_label, rarity_label, rarity_text


class ShopScreen(GameScreen):
    def __init__(self) -> None:
        super().__init__()
        self.offers: dict[int, Item] = {}
        self.sell_items: dict[int, Item] = {}
        self.buy_item_id: int | None = None
        self.sell_item_id: int | None = None

    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        yield StatusPanel("shop")
        with TabbedContent(id="shop-tabs"):
            with TabPane("Kupno", id="shop-buy-tab"):
                yield Sheet(id="shop-buy-table", cursor_type="row", zebra_stripes=True, classes="sheet")
                yield Button("Kup zaznaczone", id="shop-buy", variant="success")
            with TabPane("Sprzedaż", id="shop-sell-tab"):
                yield Sheet(id="shop-sell-table", cursor_type="row", zebra_stripes=True, classes="sheet")
                yield Button("Sprzedaj zaznaczone", id="shop-sell", variant="warning")
        yield Static(
            "Lewo i prawo zmieniają zakładkę. Góra i dół idą po liście, a na jej końcu schodzą do przycisków.",
            classes="hint",
        )
        with Horizontal(classes="actions"):
            yield Button("Szczegóły", id="shop-details")
            yield Button("Wróć", id="shop-back")
        yield Footer()

    def on_mount(self) -> None:
        buy = self.query_one("#shop-buy-table", Sheet)
        sell = self.query_one("#shop-sell-table", Sheet)
        buy.add_columns("Nazwa", "Kategoria", "Rzadkość", "Cena kupna")
        sell.add_columns("Nazwa", "Ilość", "Cena sprzedaży", "Założone")
        self.reload()
        buy.focus()

    def on_screen_resume(self) -> None:
        self.reload()

    def on_data_table_row_highlighted(self, event: DataTable.RowHighlighted) -> None:
        if event.row_key.value is None:
            return
        item_id = int(event.row_key.value)
        if event.data_table.id == "shop-buy-table":
            self.buy_item_id = item_id
        elif event.data_table.id == "shop-sell-table":
            self.sell_item_id = item_id

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "shop-buy":
            self._ask_buy()
        elif event.button.id == "shop-sell":
            self._ask_sell()
        elif event.button.id == "shop-details":
            self._details()
        elif event.button.id == "shop-back":
            self.action_back()

    def reload(self) -> None:
        self.refresh_status()
        character_id = self.character_id()
        buy = self.query_one("#shop-buy-table", Sheet)
        sell = self.query_one("#shop-sell-table", Sheet)
        buy.clear()
        sell.clear()
        self.offers.clear()
        self.sell_items.clear()
        self.buy_item_id = None
        self.sell_item_id = None

        for item in self.app.controllers.shop.offers():
            if item.id is None:
                continue
            self.offers[item.id] = item
            buy.add_row(
                rarity_text(item.name, item.rarity),
                category_label(item.category),
                rarity_text(rarity_label(item.rarity), item.rarity),
                str(item.price),
                key=str(item.id),
            )
        if self.offers:
            self.buy_item_id = next(iter(self.offers))

        if character_id is None:
            return
        for entry in self.app.controllers.inventory.list_items(character_id):
            item = entry.item
            if item.id is None:
                continue
            self.sell_items[item.id] = item
            sell.add_row(
                rarity_text(item.name, item.rarity),
                str(entry.quantity),
                str(self.app.controllers.shop.sell_price(item)),
                "tak" if entry.equipped else "—",
                key=str(item.id),
            )
        if self.sell_items:
            self.sell_item_id = next(iter(self.sell_items))

    def _ask_buy(self) -> None:
        item_id = self.buy_item_id
        item = self.offers.get(item_id or -1)
        if item is None or item_id is None:
            self.notify("Wybierz towar z lady.", severity="warning", markup=False)
            return
        self.app.push_screen(
            ConfirmScreen(
                f"Kupić „{item.name}” za {item.price} złota?",
                title="Kupno",
            ),
            lambda confirmed: self._buy(confirmed, item_id),
        )

    def _buy(self, confirmed: bool | None, item_id: int) -> None:
        if not confirmed:
            return
        character_id = self.character_id()
        if character_id is None:
            return
        result = self.app.controllers.shop.buy(character_id, item_id)
        self.tell(result)
        self.reload()

    def _ask_sell(self) -> None:
        item_id = self.sell_item_id
        item = self.sell_items.get(item_id or -1)
        if item is None or item_id is None:
            self.notify("Nie masz nic na sprzedaż.", severity="warning", markup=False)
            return
        price = self.app.controllers.shop.sell_price(item)
        self.app.push_screen(
            ConfirmScreen(
                f"Sprzedać „{item.name}” za {price} złota?",
                title="Sprzedaż",
            ),
            lambda confirmed: self._sell(confirmed, item_id),
        )

    def _sell(self, confirmed: bool | None, item_id: int) -> None:
        if not confirmed:
            return
        character_id = self.character_id()
        if character_id is None:
            return
        result = self.app.controllers.shop.sell(character_id, item_id)
        self.tell(result)
        self.reload()

    def _details(self) -> None:
        active = self.query_one("#shop-tabs", TabbedContent).active
        if active == "shop-sell-tab":
            item = self.sell_items.get(self.sell_item_id or -1)
        else:
            item = self.offers.get(self.buy_item_id or -1)
        if item is None:
            self.notify("Wybierz przedmiot.", severity="warning", markup=False)
            return
        self.app.push_screen(ItemDetailScreen(item))

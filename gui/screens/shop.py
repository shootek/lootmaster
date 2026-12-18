"""Sklep: kupno, sprzedaż i stan złota."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk

from gui import theme
from gui.dialogs import ConfirmDialog, ItemDetailDialog
from gui.formatting import bonus_summary
from gui.screens.base import Screen
from gui.widgets import AnimatedButton, Column, Row, Table, rarity_tags
from models.item import Item


class ShopScreen(Screen):
    title = "Sklep"
    hints = [("Enter", "Kup / sprzedaj"), ("←→", "Zakładka"), ("D", "Szczegóły"), ("Esc", "Wróć")]

    def __init__(self, app) -> None:
        super().__init__(app)
        self.offers: dict[str, Item] = {}
        self.sell_items: dict[str, Item] = {}

        self.book = ttk.Notebook(self)
        self.book.pack(fill="both", expand=True)

        buy_tab = tk.Frame(self.book, bg=theme.BG)
        sell_tab = tk.Frame(self.book, bg=theme.BG)
        self.book.add(buy_tab, text="Kupno")
        self.book.add(sell_tab, text="Sprzedaż")

        tags = rarity_tags() | {"poor": theme.DIM}
        self.buy_table = Table(
            buy_tab,
            [
                Column("name", "Nazwa", 240, stretch=True),
                Column("category", "Kategoria", 120),
                Column("rarity", "Rzadkość", 120),
                Column("bonus", "Działanie", 180),
                Column("price", "Cena kupna", 110, anchor="e"),
            ],
            on_activate=lambda _k: self.ask_buy(),
            tag_colors=tags,
        )
        self.buy_table.pack(fill="both", expand=True, pady=(10, 8))
        buy_bar = tk.Frame(buy_tab, bg=theme.BG)
        buy_bar.pack(fill="x")
        self.buy_btn = AnimatedButton(buy_bar, "Kup zaznaczone", self.ask_buy, variant="success")
        self.buy_btn.pack(side="left")
        self.hint(buy_bar, "Wyszarzone towary są poza zasięgiem twojej sakwy.").pack(side="left", padx=14)

        self.sell_table = Table(
            sell_tab,
            [
                Column("name", "Nazwa", 260, stretch=True),
                Column("qty", "Ilość", 70, anchor="e"),
                Column("price", "Cena sprzedaży", 140, anchor="e"),
                Column("equipped", "Założone", 100, anchor="center"),
            ],
            on_activate=lambda _k: self.ask_sell(),
            tag_colors=rarity_tags(),
        )
        self.sell_table.pack(fill="both", expand=True, pady=(10, 8))
        sell_bar = tk.Frame(sell_tab, bg=theme.BG)
        sell_bar.pack(fill="x")
        self.sell_btn = AnimatedButton(sell_bar, "Sprzedaj zaznaczone", self.ask_sell, variant="warning")
        self.sell_btn.pack(side="left")
        self.sell_empty = self.hint(sell_bar, "")
        self.sell_empty.pack(side="left", padx=14)

        bottom = tk.Frame(self, bg=theme.BG)
        bottom.pack(fill="x", pady=(10, 0))
        AnimatedButton(bottom, "Szczegóły", self.details).pack(side="left")
        AnimatedButton(bottom, "Wróć", self.back).pack(side="left", padx=10)
        self.hint(
            bottom, "Dwuklik albo Enter na towarze pyta o kupno lub sprzedaż. Strzałki ← → zmieniają zakładkę."
        ).pack(side="left", padx=10)

        for table in (self.buy_table, self.sell_table):
            table.tree.bind("<Left>", lambda _e: (self._turn(-1), "break")[1])
            table.tree.bind("<Right>", lambda _e: (self._turn(1), "break")[1])
        self.book.bind("<<NotebookTabChanged>>", lambda _e: self._focus_tab())
        self.shortcuts["d"] = self.details
        self._ready = True

    def initial_focus(self):
        return self.buy_table

    def _turn(self, step: int) -> None:
        index = (self.book.index("current") + step) % 2
        self.book.select(index)

    def _focus_tab(self) -> None:
        table = self._active_table()
        if self.focus_get() is not None:
            table.focus_table()

    def _active_table(self) -> Table:
        return self.sell_table if self.book.index("current") == 1 else self.buy_table

    def reload(self) -> None:
        gold = self.store.snapshot.gold
        self.offers = {str(i.id): i for i in self.controllers.shop.offers() if i.id is not None}
        self.buy_table.set_rows(
            [
                Row(
                    key,
                    (item.name, item.category_label, item.rarity_label, bonus_summary(item), f"{item.price} zł"),
                    "poor" if item.price > gold else item.rarity.value,
                )
                for key, item in self.offers.items()
            ]
        )
        character_id = self.store.character_id()
        entries = self.controllers.inventory.list_items(character_id) if character_id else []
        self.sell_items = {str(e.item.id): e.item for e in entries if e.item.id is not None}
        self.sell_table.set_rows(
            [
                Row(
                    str(e.item.id),
                    (
                        e.item.name,
                        str(e.quantity),
                        f"{self.controllers.shop.sell_price(e.item)} zł",
                        "✔ tak" if e.equipped else "—",
                    ),
                    e.item.rarity.value,
                )
                for e in entries
                if e.item.id is not None
            ]
        )
        self.sell_empty.configure(text="" if entries else "Nie masz nic na sprzedaż.")

    def ask_buy(self) -> None:
        key = self.buy_table.selected_key
        item = self.offers.get(key or "")
        if item is None or item.id is None:
            self.warn("Wybierz towar z lady.")
            return
        item_id = item.id
        ConfirmDialog(
            self.app,
            f"Kupić „{item.name}” za {item.price} złota?",
            lambda ok: ok and self._buy(item_id),
            title="Kupno",
        )

    def _buy(self, item_id: int) -> None:
        character_id = self.character_id()
        if character_id is not None:
            self.act(self.controllers.shop.buy(character_id, item_id))

    def ask_sell(self) -> None:
        key = self.sell_table.selected_key
        item = self.sell_items.get(key or "")
        if item is None or item.id is None:
            self.warn("Nie masz nic na sprzedaż.")
            return
        item_id = item.id
        price = self.controllers.shop.sell_price(item)
        ConfirmDialog(
            self.app,
            f"Sprzedać „{item.name}” za {price} złota?",
            lambda ok: ok and self._sell(item_id),
            title="Sprzedaż",
        )

    def _sell(self, item_id: int) -> None:
        character_id = self.character_id()
        if character_id is not None:
            self.act(self.controllers.shop.sell(character_id, item_id))

    def details(self) -> None:
        table = self._active_table()
        source = self.sell_items if table is self.sell_table else self.offers
        item = source.get(table.selected_key or "")
        if item is None:
            self.warn("Wybierz przedmiot.")
            return
        ItemDetailDialog(self.app, item)

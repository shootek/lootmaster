"""Ekwipunek: filtr, sortowanie, wyposażenie i mikstury."""

from __future__ import annotations

import tkinter as tk

from gui import theme
from gui.dialogs import ItemDetailDialog
from gui.formatting import bonus_summary
from gui.screens.base import Screen
from gui.widgets import AnimatedButton, Column, Panel, Row, Segmented, Table, WrapLabel, rarity_tags
from models.inventory import InventoryEntry
from models.item import EQUIPABLE_CATEGORIES, SLOT_FOR_CATEGORY, ItemCategory

CATEGORIES = [
    ("Wszystkie", "ALL"),
    ("Broń", "BRON"),
    ("Zbroja", "ZBROJA"),
    ("Hełmy", "HELM"),
    ("Akcesoria", "AKCESORIUM"),
    ("Mikstury", "MIKSTURA"),
    ("Materiały", "MATERIAL"),
]


class InventoryScreen(Screen):
    title = "Ekwipunek"
    hints = [
        ("Enter", "Szczegóły"),
        ("E", "Wyposaż"),
        ("Z", "Zdejmij"),
        ("U", "Użyj mikstury"),
        ("←→", "Filtr"),
        ("Esc", "Wróć"),
    ]

    def __init__(self, app) -> None:
        super().__init__(app)
        self.entries: dict[str, InventoryEntry] = {}
        bg = theme.BG

        filters = tk.Frame(self, bg=bg)
        filters.pack(fill="x", pady=(0, 10))
        self.category = Segmented(filters, CATEGORIES, "ALL", lambda _v: self.reload())
        self.category.pack(side="left")
        tk.Label(filters, text="Sortuj:", bg=bg, fg=theme.MUTED, font=self.fonts.small).pack(side="left", padx=(20, 6))
        self.sort = Segmented(filters, [("Nazwa", "name"), ("Cena", "price")], "name", lambda _v: self.reload())
        self.sort.pack(side="left")

        body = tk.Frame(self, bg=bg)
        body.pack(fill="both", expand=True)
        body.columnconfigure(0, weight=3)
        body.columnconfigure(1, weight=2, minsize=320)
        body.rowconfigure(0, weight=1)

        left = tk.Frame(body, bg=bg)
        left.grid(row=0, column=0, sticky="nsew", padx=(0, 14))
        self.table = Table(
            left,
            [
                Column("name", "Nazwa", 230, stretch=True),
                Column("category", "Kategoria", 110),
                Column("rarity", "Rzadkość", 110),
                Column("qty", "Ilość", 60, anchor="e"),
                Column("price", "Cena", 70, anchor="e"),
                Column("equipped", "Założone", 90, anchor="center"),
            ],
            on_select=self._on_select,
            on_activate=lambda _k: self.details(),
            tag_colors=rarity_tags(),
        )
        self.table.pack(fill="both", expand=True)
        self.empty = self.hint(left, "")
        self.empty.pack(anchor="w", pady=(6, 0))

        card = Panel(body, "Przedmiot")
        card.grid(row=0, column=1, sticky="nsew")
        self.card_name = tk.Label(card.body, text="", bg=theme.SURFACE, fg=theme.FG, font=self.fonts.section, anchor="w")
        self.card_name.pack(fill="x")
        self.card_meta = tk.Label(card.body, text="", bg=theme.SURFACE, fg=theme.MUTED, font=self.fonts.small, anchor="w")
        self.card_meta.pack(fill="x")
        self.card_desc = WrapLabel(card.body, "", bg=theme.SURFACE, fg=theme.FG, font=self.fonts.body)
        self.card_desc.pack(fill="x", pady=(10, 6))
        self.card_bonus = tk.Label(card.body, text="", bg=theme.SURFACE, fg=theme.GOLD, font=self.fonts.bold, anchor="w")
        self.card_bonus.pack(fill="x")

        actions = tk.Frame(card.body, bg=theme.SURFACE)
        actions.pack(side="bottom", fill="x")
        self.details_btn = AnimatedButton(actions, "Szczegóły", self.details)
        self.equip_btn = AnimatedButton(actions, "Wyposaż", self.equip, variant="primary")
        self.unequip_btn = AnimatedButton(actions, "Zdejmij", self.unequip)
        self.use_btn = AnimatedButton(actions, "Użyj mikstury", self.use, variant="success")
        back = AnimatedButton(actions, "Wróć", self.back)
        for button in (self.details_btn, self.equip_btn, self.unequip_btn, self.use_btn, back):
            button.pack(fill="x", pady=2)

        # lewo/prawo na liście zmienia filtr, jak w wersji tekstowej
        self.table.tree.bind("<Left>", lambda _e: (self.category.cycle(-1), "break")[1])
        self.table.tree.bind("<Right>", lambda _e: (self.category.cycle(1), "break")[1])
        self.shortcuts.update({"e": self.equip, "z": self.unequip, "u": self.use, "d": self.details})

    def initial_focus(self):
        return self.table

    def reload(self) -> None:
        character_id = self.store.character_id()
        if character_id is None:
            self.table.set_rows([])
            self.empty.configure(text="Brak postaci.")
            return
        category = None if self.category.value == "ALL" else self.category.value
        entries = self.controllers.inventory.list_items(character_id, category=category, sort_by=self.sort.value)
        self.entries = {str(e.item.id): e for e in entries if e.item.id is not None}
        self.table.set_rows(
            [
                Row(
                    key,
                    (
                        e.item.name,
                        e.item.category_label,
                        e.item.rarity_label,
                        str(e.quantity),
                        str(e.item.price),
                        "✔ tak" if e.equipped else "—",
                    ),
                    e.item.rarity.value,
                )
                for key, e in self.entries.items()
            ]
        )
        self.empty.configure(
            text="" if entries else "Sakwa jest pusta. W karczmie kupisz stal, a w lesie znajdziesz resztki."
        )
        self._on_select(self.table.selected_key)

    def _selected(self) -> InventoryEntry | None:
        key = self.table.selected_key
        return self.entries.get(key) if key else None

    def _on_select(self, _key: str | None) -> None:
        entry = self._selected()
        if entry is None:
            self.card_name.configure(text="Nic nie wybrano", fg=theme.DIM)
            self.card_meta.configure(text="")
            self.card_desc.set_text("")
            self.card_bonus.configure(text="")
            for button in (self.details_btn, self.equip_btn, self.unequip_btn, self.use_btn):
                button.set_disabled(True)
            return
        item = entry.item
        self.card_name.configure(text=item.name, fg=theme.RARITY_COLORS[item.rarity])
        meta = f"{item.rarity_label} · {item.category_label} · w sakwie: {entry.quantity}"
        if entry.equipped:
            meta += " · założony"
        self.card_meta.configure(text=meta)
        self.card_desc.set_text(item.description)
        self.card_bonus.configure(text=bonus_summary(item))
        # Przyciski podpowiadają, co ma sens. Zasady i tak sprawdza usługa.
        self.details_btn.set_disabled(False)
        self.equip_btn.set_disabled(item.category not in EQUIPABLE_CATEGORIES or entry.equipped)
        self.unequip_btn.set_disabled(not entry.equipped)
        self.use_btn.set_disabled(item.category is not ItemCategory.POTION)

    def details(self) -> None:
        entry = self._selected()
        if entry is None:
            self.warn("Wybierz przedmiot.")
            return
        ItemDetailDialog(self.app, entry.item, quantity=entry.quantity, equipped=entry.equipped)

    def equip(self) -> None:
        character_id = self.character_id()
        entry = self._selected()
        if character_id is None or entry is None or entry.item.id is None:
            self.warn("Wybierz przedmiot.")
            return
        self.act(self.controllers.inventory.equip(character_id, entry.item.id))

    def unequip(self) -> None:
        character_id = self.character_id()
        entry = self._selected()
        if character_id is None or entry is None:
            self.warn("Wybierz założony przedmiot.")
            return
        slot = SLOT_FOR_CATEGORY.get(entry.item.category)
        if slot is None or not entry.equipped:
            self.warn("Ten przedmiot nie jest założony.")
            return
        self.act(self.controllers.inventory.unequip(character_id, slot))

    def use(self) -> None:
        character_id = self.character_id()
        entry = self._selected()
        if character_id is None or entry is None or entry.item.id is None:
            self.warn("Wybierz miksturę.")
            return
        self.act(self.controllers.inventory.use_potion(character_id, entry.item.id))

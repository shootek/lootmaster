"""Pozycja ekwipunku: przedmiot katalogowy i posiadana ilość."""

from __future__ import annotations

from dataclasses import dataclass

from models.item import Item


@dataclass
class InventoryEntry:
    item: Item
    quantity: int
    equipped: bool

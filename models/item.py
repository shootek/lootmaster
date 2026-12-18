"""Przedmiot z katalogu: broń, zbroja, mikstura albo materiał."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class ItemCategory(str, Enum):
    WEAPON = "BRON"
    ARMOR = "ZBROJA"
    HELMET = "HELM"
    ACCESSORY = "AKCESORIUM"
    POTION = "MIKSTURA"
    MATERIAL = "MATERIAL"


class ItemRarity(str, Enum):
    COMMON = "ZWYKLY"
    UNCOMMON = "NIEZWYKLY"
    RARE = "RZADKI"
    EPIC = "EPICKI"
    LEGENDARY = "LEGENDARNY"


CATEGORY_LABELS: dict[ItemCategory, str] = {
    ItemCategory.WEAPON: "Broń",
    ItemCategory.ARMOR: "Zbroja",
    ItemCategory.HELMET: "Hełm",
    ItemCategory.ACCESSORY: "Akcesorium",
    ItemCategory.POTION: "Mikstura",
    ItemCategory.MATERIAL: "Materiał",
}

RARITY_LABELS: dict[ItemRarity, str] = {
    ItemRarity.COMMON: "Zwykły",
    ItemRarity.UNCOMMON: "Niezwykły",
    ItemRarity.RARE: "Rzadki",
    ItemRarity.EPIC: "Epicki",
    ItemRarity.LEGENDARY: "Legendarny",
}

EQUIPABLE_CATEGORIES = {
    ItemCategory.WEAPON,
    ItemCategory.ARMOR,
    ItemCategory.HELMET,
    ItemCategory.ACCESSORY,
}

SLOT_FOR_CATEGORY = {
    ItemCategory.WEAPON: "weapon",
    ItemCategory.ARMOR: "armor",
    ItemCategory.HELMET: "helmet",
    ItemCategory.ACCESSORY: "accessory",
}


@dataclass
class Item:
    id: int | None
    name: str
    description: str
    category: ItemCategory
    rarity: ItemRarity
    price: int
    strength_bonus: int = 0
    agility_bonus: int = 0
    endurance_bonus: int = 0
    heal_value: int = 0
    in_shop: bool = True

    @property
    def category_label(self) -> str:
        return CATEGORY_LABELS[self.category]

    @property
    def rarity_label(self) -> str:
        return RARITY_LABELS[self.rarity]

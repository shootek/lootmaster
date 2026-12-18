"""Formatowanie tekstów pokazywanych w interfejsie."""

from __future__ import annotations

from rich.text import Text

from models.character import CharacterProfile
from models.item import CATEGORY_LABELS, RARITY_LABELS, Item, ItemCategory, ItemRarity

RARITY_STYLE = {
    ItemRarity.COMMON: "#b7b1aa",
    ItemRarity.UNCOMMON: "#7d9a62",
    ItemRarity.RARE: "#79a9d6",
    ItemRarity.EPIC: "#b07adf",
    ItemRarity.LEGENDARY: "#e0b15a",
}

TRANSACTION_LABELS = {
    "KUPNO": "Kupno",
    "SPRZEDAZ": "Sprzedaż",
}


def rarity_text(value: str, rarity: ItemRarity) -> Text:
    return Text(value, style=RARITY_STYLE[rarity])


def category_label(category: ItemCategory) -> str:
    return CATEGORY_LABELS[category]


def rarity_label(rarity: ItemRarity) -> str:
    return RARITY_LABELS[rarity]


def bar(current: int, maximum: int, width: int = 16) -> str:
    if maximum <= 0:
        return "░" * width
    filled = round(width * max(0, current) / maximum)
    filled = min(width, max(0, filled))
    return "█" * filled + "░" * (width - filled)


def hp_style(current: int, maximum: int) -> str:
    if maximum <= 0 or current <= 0:
        return "#8c2f2f"
    ratio = current / maximum
    if ratio < 0.35:
        return "#c45a3a"
    if ratio < 0.6:
        return "#c6a15a"
    return "#7d9a62"


def item_sheet(item: Item, *, quantity: int | None = None, equipped: bool = False) -> str:
    lines = [
        item.name,
        f"{item.rarity_label} · {item.category_label}",
        "",
        item.description,
        "",
        f"Cena kupna: {item.price} złota",
        f"Cena sprzedaży: {item.price // 2} złota",
    ]
    if item.strength_bonus:
        lines.append(f"Bonus do siły: +{item.strength_bonus}")
    if item.agility_bonus:
        lines.append(f"Bonus do zręczności: +{item.agility_bonus}")
    if item.endurance_bonus:
        lines.append(f"Bonus do wytrzymałości: +{item.endurance_bonus}")
    if item.heal_value:
        lines.append(f"Leczenie: {item.heal_value} zdrowia")
    if quantity is not None:
        lines.append(f"W sakwie: {quantity}")
    if equipped:
        lines.append("Ten przedmiot jest teraz założony.")
    return "\n".join(lines)


def profile_sheet(profile: CharacterProfile) -> str:
    character = profile.character
    weapon = profile.weapon.name if profile.weapon else "brak"
    armor = profile.armor.name if profile.armor else "brak"
    helmet = profile.helmet.name if profile.helmet else "brak"
    accessory = profile.accessory.name if profile.accessory else "brak"
    next_xp = "maksimum" if profile.xp_for_next == 0 else str(profile.xp_for_next)
    return "\n".join(
        [
            f"Imię:          {character.name}",
            f"Klasa:         {character.class_label}",
            f"Poziom:        {character.level}",
            f"Doświadczenie: {profile.xp_into_level} / {next_xp}",
            f"Punkty:        {character.unspent_points}",
            f"Złoto:         {character.gold}",
            "",
            f"Siła:          {character.strength}  (efektywnie {profile.effective_strength})",
            f"Zręczność:     {character.agility}  (efektywnie {profile.effective_agility})",
            f"Wytrzymałość:  {character.endurance}  (efektywnie {profile.effective_endurance})",
            f"Zdrowie:       {character.current_health} / {character.max_health}",
            "",
            f"Broń:          {weapon}",
            f"Zbroja:        {armor}",
            f"Hełm:          {helmet}",
            f"Akcesorium:    {accessory}",
        ]
    )

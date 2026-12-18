"""Teksty dla widoku graficznego. Odpowiednik ``views/formatting.py`` bez zależności od Rich."""

from __future__ import annotations

from models.item import Item

TRANSACTION_LABELS = {
    "KUPNO": "Kupno",
    "SPRZEDAZ": "Sprzedaż",
}


def item_lines(item: Item, *, quantity: int | None = None) -> list[tuple[str, str]]:
    lines = [
        ("Cena kupna", f"{item.price} złota"),
        ("Cena sprzedaży", f"{item.price // 2} złota"),
    ]
    if item.strength_bonus:
        lines.append(("Bonus do siły", f"+{item.strength_bonus}"))
    if item.agility_bonus:
        lines.append(("Bonus do zręczności", f"+{item.agility_bonus}"))
    if item.endurance_bonus:
        lines.append(("Bonus do wytrzymałości", f"+{item.endurance_bonus}"))
    if item.heal_value:
        lines.append(("Leczenie", f"{item.heal_value} zdrowia"))
    if quantity is not None:
        lines.append(("W sakwie", str(quantity)))
    return lines


def bonus_summary(item: Item) -> str:
    parts = []
    if item.strength_bonus:
        parts.append(f"SIŁ +{item.strength_bonus}")
    if item.agility_bonus:
        parts.append(f"ZRĘ +{item.agility_bonus}")
    if item.endurance_bonus:
        parts.append(f"WYT +{item.endurance_bonus}")
    if item.heal_value:
        parts.append(f"leczy {item.heal_value}")
    return ", ".join(parts) or "—"

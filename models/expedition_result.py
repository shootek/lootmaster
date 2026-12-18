"""Wynik jednej wyprawy oraz skrót potrzebny do podglądu zlecenia."""

from __future__ import annotations

from dataclasses import dataclass

from models.quest import Quest


@dataclass
class ExpeditionResult:
    quest_name: str
    success: bool
    success_chance: int
    roll: int
    gold_gained: int
    xp_gained: int
    health_lost: int
    reward_item_name: str | None
    levels_gained: int
    new_level: int
    current_health: int
    max_health: int


@dataclass
class QuestPreview:
    quest: Quest
    chance: int | None
    blocked_reason: str | None

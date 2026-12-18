"""Sprawdza warunki osiągnięć i zapisuje nowe odblokowania."""

from __future__ import annotations

import logging
from datetime import datetime

from database.connection import fetch_one
from models.character import Character
from repositories.achievement_repository import AchievementRepository
from repositories.character_repository import CharacterRepository

logger = logging.getLogger("lootmaster.achievements")


def _now() -> str:
    return datetime.now().replace(microsecond=0).isoformat(sep=" ")


class AchievementService:
    """Reguły są krótkie i czytelne: każda para to kod oraz warunek na postaci."""

    def __init__(self, characters: CharacterRepository, achievements: AchievementRepository) -> None:
        self.characters = characters
        self.achievements = achievements
        self.last_unlocked: list[str] = []

    def list_for(self, connection, character_id: int):
        return self.achievements.list_for_character(connection, character_id)

    def sync(self, connection, character_id: int) -> list[str]:
        """Odblokowuje to, co właśnie zostało spełnione. Zwraca nowe nazwy."""
        character = self.characters.get_by_id(connection, character_id)
        if character is None:
            self.last_unlocked = []
            return []
        owned = self.achievements.unlocked_codes(connection, character_id)
        unlocked: list[str] = []
        for code, name, condition in self._rules(connection, character):
            if code in owned or not condition:
                continue
            self.achievements.unlock(connection, character_id, code, _now())
            unlocked.append(name)
            logger.info("Osiągnięcie %s dla postaci %s", code, character_id)
        self.last_unlocked = unlocked
        return unlocked

    def _rules(self, connection, character: Character) -> list[tuple[str, str, bool]]:
        character_id = character.id
        successes = self._count(
            connection,
            "SELECT COUNT(*) AS total FROM expedition_history WHERE character_id = ? AND success = 1",
            character_id,
        )
        failures = self._count(
            connection,
            "SELECT COUNT(*) AS total FROM expedition_history WHERE character_id = ? AND success = 0",
            character_id,
        )
        purchases = self._count(
            connection,
            """
            SELECT COUNT(*) AS total FROM transaction_history
            WHERE character_id = ? AND transaction_type = 'KUPNO'
            """,
            character_id,
        )
        slots_full = None not in (
            character.equipped_weapon_id,
            character.equipped_armor_id,
            character.equipped_helmet_id,
            character.equipped_accessory_id,
        )
        return [
            ("pierwsza_krew", "Pierwsza krew", successes >= 1),
            ("blizna", "Blizna", failures >= 1),
            ("kupiec", "Kupiec", purchases >= 1),
            ("weteran", "Weteran", character.level >= 3),
            ("sakwa", "Pełna sakwa", character.gold >= 250),
            ("zbrojownia", "Zbrojownia", slots_full),
        ]

    @staticmethod
    def _count(connection, sql: str, character_id: int | None) -> int:
        if character_id is None:
            return 0
        row = fetch_one(connection, sql, (character_id,))
        return int(row["total"]) if row else 0

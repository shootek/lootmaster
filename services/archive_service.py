"""Eksport karty postaci i kopia pliku bazy. Nie zmienia stanu gry."""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from config import DATA_DIR
from database.connection import Database
from services.achievement_service import AchievementService
from services.character_service import CharacterService
from services.exceptions import NotFoundError
from services.expedition_service import ExpeditionService

_SAFE_NAME = re.compile(r"[^A-Za-z0-9_-]+")


class ArchiveService:
    def __init__(
        self,
        db: Database,
        characters: CharacterService,
        expeditions: ExpeditionService,
        achievements: AchievementService,
    ) -> None:
        self.db = db
        self.characters = characters
        self.expeditions = expeditions
        self.achievements = achievements

    def export_character(self, character_id: int, destination: Path | None = None) -> Path:
        """Zapisuje statystyki, ekwipunek i bilans wypraw do pliku JSON."""
        profile = self.characters.get_profile(character_id)
        if profile is None or profile.character.id is None:
            raise NotFoundError("Nie znaleziono postaci.")
        stats = self.expeditions.statistics(character_id)
        with self.db.session() as connection:
            achievements = self.achievements.list_for(connection, character_id)
        character = profile.character
        payload = {
            "name": character.name,
            "class": character.class_label,
            "level": character.level,
            "experience": character.experience,
            "unspent_points": character.unspent_points,
            "gold": character.gold,
            "health": {"current": character.current_health, "max": character.max_health},
            "attributes": {
                "strength": profile.effective_strength,
                "agility": profile.effective_agility,
                "endurance": profile.effective_endurance,
            },
            "equipment": {
                "weapon": profile.weapon.name if profile.weapon else None,
                "armor": profile.armor.name if profile.armor else None,
                "helmet": profile.helmet.name if profile.helmet else None,
                "accessory": profile.accessory.name if profile.accessory else None,
            },
            "expeditions": {
                "completed": stats.completed,
                "successes": stats.successes,
                "failures": stats.failures,
                "gold": stats.total_gold,
                "experience": stats.total_xp,
                "hardest_success": stats.highest_success_difficulty,
                "levels_gained": character.level - 1,
            },
            "achievements": [item.name for item in achievements if item.unlocked],
        }
        target = destination or self._export_path(character.name)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        return target

    def backup_database(self) -> Path:
        """Kopiuje plik bazy do data/backups. Zapis gry zostaje na swoim miejscu."""
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target = DATA_DIR / "backups" / f"lootmaster_{stamp}.db"
        target.parent.mkdir(parents=True, exist_ok=True)
        source = self.db.connect()
        try:
            copy = sqlite3.connect(target)
            try:
                source.backup(copy)
            finally:
                copy.close()
        finally:
            source.close()
        return target

    @staticmethod
    def _export_path(name: str) -> Path:
        safe = _SAFE_NAME.sub("_", name).strip("_") or "postac"
        return DATA_DIR / "exports" / f"{safe}.json"

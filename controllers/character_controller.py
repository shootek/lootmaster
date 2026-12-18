"""Akcje ekranu postaci: utworzenie, podgląd, odpoczynek i zapis."""

from __future__ import annotations

from database.connection import Database
from models.achievement import Achievement
from models.character import CLASS_PRESETS, Character, CharacterProfile
from models.history import ExpeditionStats
from services.achievement_service import AchievementService
from services.archive_service import ArchiveService
from services.character_service import CharacterService
from services.exceptions import LootMasterError
from services.expedition_service import ExpeditionService

from controllers.common import ActionResult


class CharacterController:
    def __init__(
        self,
        db: Database,
        service: CharacterService,
        expeditions: ExpeditionService,
        achievements: AchievementService,
        archive: ArchiveService,
    ) -> None:
        self.db = db
        self.service = service
        self.expeditions = expeditions
        self.achievements = achievements
        self.archive = archive

    def has_character(self) -> bool:
        return self.service.get_active() is not None

    def active(self) -> Character | None:
        return self.service.get_active()

    def profile(self) -> CharacterProfile | None:
        return self.service.get_profile()

    def class_description(self, class_name: str) -> str:
        preset = CLASS_PRESETS.get(class_name)
        if preset is None:
            return "Wybierz klasę, żeby zobaczyć, jak walczy."
        return (
            f"{preset.label}: siła {preset.strength}, zręczność {preset.agility}, "
            f"wytrzymałość {preset.endurance}, zdrowie {preset.max_health}. {preset.description}"
        )

    def create(self, name: str, class_name: str) -> ActionResult:
        try:
            character = self.service.create_character(name, class_name)
        except LootMasterError as error:
            return ActionResult(False, str(error))
        return ActionResult(
            True,
            "Twoja stal jest gotowa. Niech noc nie zastanie cię bez broni.",
            character,
        )

    def rest(self) -> ActionResult:
        character = self.service.get_active()
        if character is None or character.id is None:
            return ActionResult(False, "Najpierw utwórz postać.")
        try:
            updated, healed = self.service.rest(character.id)
        except LootMasterError as error:
            return ActionResult(False, str(error))
        if healed == 0:
            return ActionResult(True, "Nie potrzebujesz odpoczynku. Zdrowie jest pełne.", updated)
        return ActionResult(
            True,
            f"Zwijasz się przy dogasającym ognisku. Odzyskujesz {healed} zdrowia.",
            updated,
        )

    def save(self) -> ActionResult:
        self.db.checkpoint()
        return ActionResult(True, "Księga została zapisana. Możesz wrócić do niej później.")

    def spend(self, stat: str) -> ActionResult:
        character = self.service.get_active()
        if character is None or character.id is None:
            return ActionResult(False, "Najpierw utwórz postać.")
        labels = {"strength": "siłę", "agility": "zręczność", "endurance": "wytrzymałość"}
        try:
            updated = self.service.spend_point(character.id, stat)
        except LootMasterError as error:
            return ActionResult(False, str(error))
        return ActionResult(True, f"Punkt rozwoju wzmacnia {labels.get(stat, stat)}.", updated)

    def statistics(self) -> ExpeditionStats | None:
        character = self.service.get_active()
        if character is None or character.id is None:
            return None
        return self.expeditions.statistics(character.id)

    def achievement_list(self) -> list[Achievement]:
        character = self.service.get_active()
        if character is None or character.id is None:
            return []
        with self.db.session() as connection:
            return self.achievements.list_for(connection, character.id)

    def export_stats(self) -> ActionResult:
        character = self.service.get_active()
        if character is None or character.id is None:
            return ActionResult(False, "Najpierw utwórz postać.")
        try:
            path = self.archive.export_character(character.id)
        except LootMasterError as error:
            return ActionResult(False, str(error))
        return ActionResult(True, f"Karta zapisana w {path.name}.")

    def backup(self) -> ActionResult:
        path = self.archive.backup_database()
        return ActionResult(True, f"Kopia bazy: {path.name}.")

"""Akcje tablicy zleceń i historii wypraw."""

from __future__ import annotations

from models.expedition_result import ExpeditionResult, QuestPreview
from models.history import ExpeditionRecord, ExpeditionStats
from models.quest import Quest
from services.exceptions import LootMasterError
from services.expedition_service import ExpeditionService

from controllers.common import ActionResult


class ExpeditionController:
    def __init__(self, service: ExpeditionService) -> None:
        self.service = service

    def quests(self) -> list[Quest]:
        return self.service.list_quests()

    def preview(self, character_id: int, quest_id: int) -> QuestPreview:
        return self.service.preview(character_id, quest_id)

    def embark(self, character_id: int, quest_id: int) -> ActionResult:
        try:
            result = self.service.embark(character_id, quest_id)
        except LootMasterError as error:
            return ActionResult(False, str(error))
        return ActionResult(True, self._message(result), result)

    def history(self, character_id: int) -> list[ExpeditionRecord]:
        return self.service.list_history(character_id)

    def statistics(self, character_id: int) -> ExpeditionStats:
        return self.service.statistics(character_id)

    @staticmethod
    def _message(result: ExpeditionResult) -> str:
        if result.success:
            parts = ["Potwór został pokonany. Nagroda należy do ciebie."]
            parts.append(f"Złoto: {result.gold_gained}. Doświadczenie: {result.xp_gained}.")
            if result.reward_item_name:
                parts.append(f"Wśród szczątków znajdujesz: {result.reward_item_name}.")
            if result.levels_gained:
                parts.append(f"Awansujesz na poziom {result.new_level}.")
            return " ".join(parts)
        return (
            f"Wyprawa nie powiodła się. Wycofujesz się ranny i tracisz {result.health_lost} zdrowia."
        )

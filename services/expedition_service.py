"""Polowanie: szansa, losowanie, nagrody i zapis historii."""

from __future__ import annotations

import logging
import random
from datetime import datetime

from config import (
    DROP_CHANCE_PERCENT,
    ENDURANCE_CHANCE_DIVISOR,
    FAILURE_DAMAGE_PER_DIFFICULTY,
    MAX_SUCCESS_CHANCE,
    MIN_FAILURE_DAMAGE,
    MIN_SUCCESS_CHANCE,
)
from database.connection import Database
from models.expedition_result import ExpeditionResult, QuestPreview
from models.history import ExpeditionRecord, ExpeditionStats
from models.quest import Quest
from repositories.character_repository import CharacterRepository
from repositories.history_repository import HistoryRepository
from repositories.inventory_repository import InventoryRepository
from repositories.item_repository import ItemRepository
from repositories.quest_repository import QuestRepository
from services.character_service import CharacterService
from services.exceptions import (
    CharacterIncapacitatedError,
    InsufficientLevelError,
    NotFoundError,
)

logger = logging.getLogger("lootmaster.expedition")


def calculate_success_chance(strength: int, agility: int, difficulty: int, endurance: int = 0) -> int:
    """Szansa powodzenia w procentach.

    ``50 + 3 * zręczność + 2 * siła + wytrzymałość // 3 - 10 * trudność``.
    Wszystkie trzy statystyki są efektywne, czyli z bonusem ekwipunku.
    Zręczność waży najwięcej przy trafieniu, siła nieco mniej,
    wytrzymałość daje skromny przyrost szansy i głównie chroni zdrowie.
    Wynik jest obcinany do zakresu 5–95.
    """
    chance = 50 + 3 * agility + 2 * strength + endurance // ENDURANCE_CHANCE_DIVISOR - 10 * difficulty
    if chance < MIN_SUCCESS_CHANCE:
        return MIN_SUCCESS_CHANCE
    if chance > MAX_SUCCESS_CHANCE:
        return MAX_SUCCESS_CHANCE
    return chance


def calculate_health_loss(difficulty: int, endurance: int, current_health: int) -> int:
    """Obrażenia przy porażce. Zdrowie nie spada poniżej zera.

    ``max(5, trudność * 15 - wytrzymałość)``, ale nie więcej niż aktualne HP.
    Wytrzymałość jest efektywna, więc zbroja zmniejsza ranę.
    """
    raw = difficulty * FAILURE_DAMAGE_PER_DIFFICULTY - endurance
    damage = max(MIN_FAILURE_DAMAGE, raw)
    return min(current_health, damage)


def _now() -> str:
    return datetime.now().replace(microsecond=0).isoformat(sep=" ")


class ExpeditionService:
    def __init__(
        self,
        db: Database,
        characters: CharacterRepository,
        items: ItemRepository,
        inventory: InventoryRepository,
        quests: QuestRepository,
        history: HistoryRepository,
        character_service: CharacterService,
        rng: random.Random | None = None,
        achievements=None,
    ) -> None:
        self.db = db
        self.characters = characters
        self.items = items
        self.inventory = inventory
        self.quests = quests
        self.history = history
        self.character_service = character_service
        self.rng = rng or random.Random()
        self.achievements = achievements

    def list_quests(self) -> list[Quest]:
        with self.db.session() as connection:
            return self.quests.list_all(connection)

    def preview(self, character_id: int, quest_id: int) -> QuestPreview:
        with self.db.session() as connection:
            character = self.characters.get_by_id(connection, character_id)
            quest = self.quests.get_by_id(connection, quest_id)
            if character is None:
                raise NotFoundError("Nie znaleziono postaci.")
            if quest is None:
                raise NotFoundError("Nie ma takiego zlecenia.")
            if character.current_health <= 0:
                return QuestPreview(
                    quest,
                    None,
                    "Nie utrzymasz broni przy zerowym zdrowiu. Odpocznij albo wypij miksturę.",
                )
            if character.level < quest.required_level:
                return QuestPreview(
                    quest,
                    None,
                    f"To zlecenie wymaga poziomu {quest.required_level}.",
                )
            profile = self.character_service.build_profile(connection, character)
            chance = calculate_success_chance(
                profile.effective_strength,
                profile.effective_agility,
                quest.difficulty,
                profile.effective_endurance,
            )
            return QuestPreview(quest, chance, None)

    def embark(self, character_id: int, quest_id: int) -> ExpeditionResult:
        with self.db.transaction() as connection:
            character = self.characters.get_by_id(connection, character_id)
            quest = self.quests.get_by_id(connection, quest_id)
            if character is None or character.id is None:
                raise NotFoundError("Nie znaleziono postaci.")
            if quest is None or quest.id is None:
                raise NotFoundError("Nie ma takiego zlecenia.")
            if character.current_health <= 0:
                raise CharacterIncapacitatedError(
                    "Nie utrzymasz broni przy zerowym zdrowiu. Odpocznij albo wypij miksturę."
                )
            if character.level < quest.required_level:
                raise InsufficientLevelError(
                    f"To zlecenie wymaga poziomu {quest.required_level}. Wróć, gdy blizn będzie więcej."
                )

            profile = self.character_service.build_profile(connection, character)
            chance = calculate_success_chance(
                profile.effective_strength,
                profile.effective_agility,
                quest.difficulty,
                profile.effective_endurance,
            )
            roll = self.rng.randint(1, 100)
            success = roll <= chance
            gold_gained = 0
            xp_gained = 0
            health_lost = 0
            reward_item_id = None
            reward_name = None
            levels_gained = 0

            if success:
                gold_gained = quest.gold_reward
                xp_gained = quest.xp_reward
                if not self.characters.change_gold(connection, character.id, gold_gained):
                    raise NotFoundError("Nie znaleziono postaci.")
                levels_gained = self.character_service.add_experience(character.id, xp_gained, connection)
                reward = self._roll_material(connection)
                if reward is not None and reward.id is not None:
                    reward_item_id = reward.id
                    reward_name = reward.name
                    self.inventory.add_quantity(connection, character.id, reward.id, 1)
            else:
                health_lost = calculate_health_loss(
                    quest.difficulty,
                    profile.effective_endurance,
                    character.current_health,
                )
                self.characters.set_health(
                    connection,
                    character.id,
                    character.current_health - health_lost,
                )

            self.history.add_expedition(
                connection,
                character_id=character.id,
                quest_id=quest.id,
                success=success,
                gold_gained=gold_gained,
                xp_gained=xp_gained,
                health_lost=health_lost,
                item_reward_id=reward_item_id,
                success_chance=chance,
                created_at=_now(),
            )
            if self.achievements is not None:
                self.achievements.sync(connection, character.id)
            updated = self.characters.get_by_id(connection, character.id)
            if updated is None:
                raise NotFoundError("Nie znaleziono postaci.")
            logger.info(
                "Wyprawa: postać=%s zlecenie=%s sukces=%s szansa=%s rzut=%s",
                character.id,
                quest.name,
                success,
                chance,
                roll,
            )
            return ExpeditionResult(
                quest_name=quest.name,
                success=success,
                success_chance=chance,
                roll=roll,
                gold_gained=gold_gained,
                xp_gained=xp_gained,
                health_lost=health_lost,
                reward_item_name=reward_name,
                levels_gained=levels_gained,
                new_level=updated.level,
                current_health=updated.current_health,
                max_health=updated.max_health,
            )

    def list_history(self, character_id: int) -> list[ExpeditionRecord]:
        with self.db.session() as connection:
            return self.history.list_expeditions(connection, character_id)

    def statistics(self, character_id: int) -> ExpeditionStats:
        with self.db.session() as connection:
            return self.history.stats(connection, character_id)

    def _roll_material(self, connection):
        if self.rng.randint(1, 100) > DROP_CHANCE_PERCENT:
            return None
        materials = self.items.list_materials(connection)
        if not materials:
            return None
        index = self.rng.randint(0, len(materials) - 1)
        return materials[index]

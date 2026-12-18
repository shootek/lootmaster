"""Składa repozytoria, usługi, kontrolery i aplikację."""

from __future__ import annotations

import logging
import random
from dataclasses import dataclass
from pathlib import Path

from config import DB_PATH, LOG_PATH
from controllers.character_controller import CharacterController
from controllers.expedition_controller import ExpeditionController
from controllers.inventory_controller import InventoryController
from controllers.shop_controller import ShopController
from database.connection import Database
from database.seed import seed_database
from repositories.achievement_repository import AchievementRepository
from repositories.character_repository import CharacterRepository
from repositories.history_repository import HistoryRepository
from repositories.inventory_repository import InventoryRepository
from repositories.item_repository import ItemRepository
from repositories.quest_repository import QuestRepository
from services.achievement_service import AchievementService
from services.archive_service import ArchiveService
from services.character_service import CharacterService
from services.expedition_service import ExpeditionService
from services.inventory_service import InventoryService
from services.shop_service import ShopService


@dataclass
class Controllers:
    character: CharacterController
    inventory: InventoryController
    shop: ShopController
    expedition: ExpeditionController


@dataclass
class AppContext:
    """Wszystko, czego potrzebują testy i interfejs. Składane w jednym miejscu."""

    db: Database
    characters: CharacterRepository
    items: ItemRepository
    inventory_repo: InventoryRepository
    quests: QuestRepository
    history: HistoryRepository
    character_service: CharacterService
    inventory_service: InventoryService
    shop_service: ShopService
    expedition_service: ExpeditionService
    achievement_service: AchievementService
    archive_service: ArchiveService
    controllers: Controllers


def setup_logging(log_path: Path = LOG_PATH) -> None:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=log_path,
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        encoding="utf-8",
    )


def build_context(db_path: Path | None = None, rng: random.Random | None = None) -> AppContext:
    db = Database(db_path or DB_PATH)
    db.initialize()
    seed_database(db)

    characters = CharacterRepository()
    items = ItemRepository()
    inventory_repo = InventoryRepository()
    quests = QuestRepository()
    history = HistoryRepository()
    achievement_repo = AchievementRepository()
    achievement_service = AchievementService(characters, achievement_repo)

    character_service = CharacterService(db, characters, items, inventory_repo, achievement_service)
    inventory_service = InventoryService(db, characters, items, inventory_repo, achievement_service)
    shop_service = ShopService(db, characters, items, inventory_repo, history, achievement_service)
    expedition_service = ExpeditionService(
        db,
        characters,
        items,
        inventory_repo,
        quests,
        history,
        character_service,
        rng=rng,
        achievements=achievement_service,
    )
    archive_service = ArchiveService(db, character_service, expedition_service, achievement_service)
    controllers = Controllers(
        character=CharacterController(
            db,
            character_service,
            expedition_service,
            achievement_service,
            archive_service,
        ),
        inventory=InventoryController(inventory_service),
        shop=ShopController(shop_service),
        expedition=ExpeditionController(expedition_service),
    )
    return AppContext(
        db=db,
        characters=characters,
        items=items,
        inventory_repo=inventory_repo,
        quests=quests,
        history=history,
        character_service=character_service,
        inventory_service=inventory_service,
        shop_service=shop_service,
        expedition_service=expedition_service,
        achievement_service=achievement_service,
        archive_service=archive_service,
        controllers=controllers,
    )

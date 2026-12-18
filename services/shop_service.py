"""Kupno i sprzedaż. Złoto, sakwa i historia zmieniają się w jednej transakcji."""

from __future__ import annotations

import logging
from datetime import datetime

from config import SELL_PRICE_DIVISOR
from database.connection import Database
from models.character import Character
from models.history import TransactionRecord
from models.item import Item
from repositories.character_repository import CharacterRepository
from repositories.history_repository import HistoryRepository
from repositories.inventory_repository import InventoryRepository
from repositories.item_repository import ItemRepository
from services.exceptions import (
    EquippedItemError,
    ItemNotOwnedError,
    NotEnoughGoldError,
    NotFoundError,
    ValidationError,
)

logger = logging.getLogger("lootmaster.shop")

BUY = "KUPNO"
SELL = "SPRZEDAZ"


def sell_unit_price(catalog_price: int) -> int:
    """Połowa ceny katalogowej, zaokrąglona w dół."""
    return catalog_price // SELL_PRICE_DIVISOR


def _now() -> str:
    return datetime.now().replace(microsecond=0).isoformat(sep=" ")


class ShopService:
    def __init__(
        self,
        db: Database,
        characters: CharacterRepository,
        items: ItemRepository,
        inventory: InventoryRepository,
        history: HistoryRepository,
        achievements=None,
    ) -> None:
        self.db = db
        self.characters = characters
        self.items = items
        self.inventory = inventory
        self.history = history
        self.achievements = achievements

    def list_offers(self) -> list[Item]:
        with self.db.session() as connection:
            return self.items.list_shop(connection)

    def list_transactions(self, character_id: int) -> list[TransactionRecord]:
        with self.db.session() as connection:
            return self.history.list_transactions(connection, character_id)

    def buy(self, character_id: int, item_id: int, quantity: int = 1) -> Character:
        self._check_quantity(quantity)
        with self.db.transaction() as connection:
            character = self._require_character(connection, character_id)
            item = self.items.get_by_id(connection, item_id)
            if item is None or not item.in_shop:
                raise ValidationError("Tego przedmiotu nie ma w sklepie.")
            total = item.price * quantity
            paid = self.characters.change_gold(connection, character_id, -total)
            if not paid:
                raise NotEnoughGoldError("Nie masz wystarczającej ilości złota.")
            self.inventory.add_quantity(connection, character_id, item_id, quantity)
            self.history.add_transaction(
                connection,
                character_id=character_id,
                item_id=item_id,
                transaction_type=BUY,
                quantity=quantity,
                unit_price=item.price,
                total_price=total,
                created_at=_now(),
            )
            logger.info("Zakup: postać %s, przedmiot %s, sztuk %s", character_id, item.name, quantity)
            if self.achievements is not None:
                self.achievements.sync(connection, character_id)
            refreshed = self.characters.get_by_id(connection, character.id or character_id)
            if refreshed is None:
                raise NotFoundError("Nie znaleziono postaci.")
            return refreshed

    def sell(self, character_id: int, item_id: int, quantity: int = 1) -> Character:
        self._check_quantity(quantity)
        with self.db.transaction() as connection:
            character = self._require_character(connection, character_id)
            if item_id in character.equipped_item_ids():
                raise EquippedItemError("Nie można sprzedać aktualnie wyposażonego przedmiotu.")
            item = self.items.get_by_id(connection, item_id)
            if item is None:
                raise NotFoundError("Nie ma takiego przedmiotu w katalogu.")
            owned = self.inventory.get_quantity(connection, character_id, item_id)
            if owned < quantity:
                raise ItemNotOwnedError("Nie można sprzedać przedmiotu, którego postać nie posiada.")

            unit = sell_unit_price(item.price)
            total = unit * quantity
            removed = self.inventory.remove_quantity(connection, character_id, item_id, quantity)
            if not removed:
                raise ItemNotOwnedError("Nie można sprzedać przedmiotu, którego postać nie posiada.")
            paid = self.characters.change_gold(connection, character_id, total)
            if not paid:
                raise ValidationError("Nie udało się doliczyć złota.")
            self.history.add_transaction(
                connection,
                character_id=character_id,
                item_id=item_id,
                transaction_type=SELL,
                quantity=quantity,
                unit_price=unit,
                total_price=total,
                created_at=_now(),
            )
            logger.info("Sprzedaż: postać %s, przedmiot %s, sztuk %s", character_id, item.name, quantity)
            if self.achievements is not None:
                self.achievements.sync(connection, character_id)
            refreshed = self.characters.get_by_id(connection, character_id)
            if refreshed is None:
                raise NotFoundError("Nie znaleziono postaci.")
            return refreshed

    def _require_character(self, connection, character_id: int) -> Character:
        character = self.characters.get_by_id(connection, character_id)
        if character is None:
            raise NotFoundError("Nie znaleziono postaci.")
        return character

    @staticmethod
    def _check_quantity(quantity: int) -> None:
        if quantity < 1:
            raise ValidationError("Ilość w transakcji musi być dodatnia.")

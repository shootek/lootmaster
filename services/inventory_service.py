"""Ekwipunek: przeglądanie, wyposażanie i mikstury."""

from __future__ import annotations

import logging

from config import HP_PER_GEAR_ENDURANCE
from database.connection import Database
from models.inventory import InventoryEntry
from models.item import EQUIPABLE_CATEGORIES, SLOT_FOR_CATEGORY, Item, ItemCategory
from repositories.character_repository import CharacterRepository
from repositories.inventory_repository import InventoryRepository
from repositories.item_repository import ItemRepository
from services.exceptions import ItemNotOwnedError, NotFoundError, ValidationError

logger = logging.getLogger("lootmaster.inventory")


class InventoryService:
    def __init__(
        self,
        db: Database,
        characters: CharacterRepository,
        items: ItemRepository,
        inventory: InventoryRepository,
        achievements=None,
    ) -> None:
        self.db = db
        self.characters = characters
        self.items = items
        self.inventory = inventory
        self.achievements = achievements

    def list_items(
        self,
        character_id: int,
        *,
        category: str | None = None,
        sort_by: str = "name",
    ) -> list[InventoryEntry]:
        if category is not None and category not in {item.value for item in ItemCategory}:
            raise ValidationError("Nieznana kategoria przedmiotu.")
        if sort_by not in {"name", "price"}:
            raise ValidationError("Można sortować po nazwie albo cenie.")

        with self.db.session() as connection:
            entries = self.inventory.list_for_character(connection, character_id)

        if category is not None:
            entries = [entry for entry in entries if entry.item.category.value == category]
        if sort_by == "price":
            entries.sort(key=lambda entry: (entry.item.price, entry.item.name.casefold()))
        else:
            entries.sort(key=lambda entry: entry.item.name.casefold())
        return entries

    def add_item(self, character_id: int, item_id: int, quantity: int = 1) -> None:
        if quantity <= 0:
            raise ValidationError("Ilość przedmiotów nie może być ujemna ani zerowa.")
        with self.db.transaction() as connection:
            self._require_character(connection, character_id)
            if self.items.get_by_id(connection, item_id) is None:
                raise NotFoundError("Nie ma takiego przedmiotu w katalogu.")
            self.inventory.add_quantity(connection, character_id, item_id, quantity)

    def remove_item(self, character_id: int, item_id: int, quantity: int = 1) -> None:
        if quantity <= 0:
            raise ValidationError("Ilość przedmiotów nie może być ujemna ani zerowa.")
        with self.db.transaction() as connection:
            character = self._require_character(connection, character_id)
            if item_id in character.equipped_item_ids():
                raise ValidationError("Najpierw zdejmij wyposażony przedmiot.")
            removed = self.inventory.remove_quantity(connection, character_id, item_id, quantity)
            if not removed:
                raise ItemNotOwnedError("Postać nie ma tylu sztuk tego przedmiotu.")

    def equip(self, character_id: int, item_id: int) -> None:
        with self.db.transaction() as connection:
            self._require_character(connection, character_id)
            if self.inventory.get_quantity(connection, character_id, item_id) < 1:
                raise ItemNotOwnedError("Postać nie może wyposażyć przedmiotu, którego nie posiada.")
            item = self.items.get_by_id(connection, item_id)
            if item is None:
                raise NotFoundError("Nie ma takiego przedmiotu w katalogu.")
            slot = SLOT_FOR_CATEGORY.get(item.category)
            if slot is None or item.category not in EQUIPABLE_CATEGORIES:
                raise ValidationError("Wyposażyć można broń, zbroję, hełm albo akcesorium.")
            character = self._require_character(connection, character_id)
            previous = self._item_in_slot(connection, character, slot)
            if previous is not None and previous.id == item.id:
                return
            self.characters.set_equipped(connection, character_id, slot, item_id)
            self._move_gear_health(connection, character, previous, item)
            if self.achievements is not None:
                self.achievements.sync(connection, character_id)
            logger.info("Postać %s wyposaża %s", character_id, item.name)

    def unequip(self, character_id: int, slot: str) -> None:
        if slot not in SLOT_FOR_CATEGORY.values():
            raise ValidationError("Nieznany slot wyposażenia.")
        with self.db.transaction() as connection:
            character = self._require_character(connection, character_id)
            previous = self._item_in_slot(connection, character, slot)
            if previous is None:
                raise ValidationError("Ten slot jest pusty.")
            self.characters.set_equipped(connection, character_id, slot, None)
            self._move_gear_health(connection, character, previous, None)

    def _item_in_slot(self, connection, character, slot: str) -> Item | None:
        item_id = {
            "weapon": character.equipped_weapon_id,
            "armor": character.equipped_armor_id,
            "helmet": character.equipped_helmet_id,
            "accessory": character.equipped_accessory_id,
        }[slot]
        if item_id is None:
            return None
        return self.items.get_by_id(connection, item_id)

    def _move_gear_health(self, connection, character, previous: Item | None, new_item: Item | None) -> None:
        """Wytrzymałość z przedmiotu podnosi albo obniża zapisane maksymalne HP.

        Dzięki temu limit zdrowia w bazie zgadza się z założonym ekwipunkiem
        i warunek ``current_health <= max_health`` pozostaje prawdziwy.
        """
        previous_bonus = previous.endurance_bonus if previous else 0
        new_bonus = new_item.endurance_bonus if new_item else 0
        delta = (new_bonus - previous_bonus) * HP_PER_GEAR_ENDURANCE
        if delta == 0 or character.id is None:
            return
        max_health = max(1, character.max_health + delta)
        if delta > 0:
            current_health = min(max_health, character.current_health + delta)
        else:
            current_health = min(character.current_health, max_health)
        self.characters.set_vitals(connection, character.id, max_health, current_health)

    def use_potion(self, character_id: int, item_id: int) -> int:
        """Wypija miksturę. Zwraca liczbę przywróconych punktów zdrowia."""
        with self.db.transaction() as connection:
            character = self._require_character(connection, character_id)
            if self.inventory.get_quantity(connection, character_id, item_id) < 1:
                raise ItemNotOwnedError("Nie masz tej mikstury.")
            item = self.items.get_by_id(connection, item_id)
            if item is None or item.category != ItemCategory.POTION:
                raise ValidationError("To nie jest mikstura.")
            if item.heal_value <= 0:
                raise ValidationError("Ta mikstura nic nie leczy.")
            if character.current_health >= character.max_health:
                raise ValidationError("Zdrowie jest już pełne.")

            healed = min(item.heal_value, character.max_health - character.current_health)
            self.characters.set_health(connection, character_id, character.current_health + healed)
            removed = self.inventory.remove_quantity(connection, character_id, item_id, 1)
            if not removed:
                raise ItemNotOwnedError("Nie masz tej mikstury.")
            logger.info("Postać %s leczy się o %s", character_id, healed)
            return healed

    def _require_character(self, connection, character_id: int):
        character = self.characters.get_by_id(connection, character_id)
        if character is None:
            raise NotFoundError("Nie znaleziono postaci.")
        return character

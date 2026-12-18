"""Tworzenie postaci, awanse i odpoczynek."""

from __future__ import annotations

import logging
import re
from datetime import datetime

from config import (
    HP_PER_ENDURANCE_POINT,
    LEVEL_HP,
    MAX_LEVEL,
    MAX_NAME_LENGTH,
    POINTS_PER_LEVEL,
    REST_HEAL_RATIO,
    STARTING_EXPERIENCE,
    STARTING_GOLD,
    STARTING_LEVEL,
    STARTER_POTION_NAME,
)
from database.connection import Database
from models.character import (
    CLASS_PRESETS,
    Character,
    CharacterProfile,
    cumulative_xp_for_level,
    xp_to_advance,
)
from repositories.character_repository import CharacterRepository
from repositories.inventory_repository import InventoryRepository
from repositories.item_repository import ItemRepository
from services.exceptions import NotFoundError, ValidationError

SPENDABLE_STATS = ("strength", "agility", "endurance")

logger = logging.getLogger("lootmaster.character")

_NAME_PATTERN = re.compile(
    r"^[A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]+(?:[ '\-][A-Za-zĄĆĘŁŃÓŚŹŻąćęłńóśźż]+)*$"
)


def _now() -> str:
    return datetime.now().replace(microsecond=0).isoformat(sep=" ")


class CharacterService:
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

    def get_active(self) -> Character | None:
        with self.db.session() as connection:
            return self.characters.get_active(connection)

    def get_profile(self, character_id: int | None = None) -> CharacterProfile | None:
        with self.db.session() as connection:
            character = (
                self.characters.get_by_id(connection, character_id)
                if character_id is not None
                else self.characters.get_active(connection)
            )
            if character is None or character.id is None:
                return None
            return self.build_profile(connection, character)

    def create_character(self, name: str, class_name: str) -> Character:
        """Zakłada nową postać. Jeśli księga już istnieje, zastępuje ją."""
        clean_name = self._validate_name(name)
        preset = CLASS_PRESETS.get(class_name)
        if preset is None:
            raise ValidationError("Wybierz klasę: wojownik, łowca albo wiedźmin.")

        with self.db.transaction() as connection:
            current = self.characters.get_active(connection)
            if current is not None and current.id is not None:
                self.characters.delete(connection, current.id)

            character = self.characters.insert(
                connection,
                Character(
                    id=None,
                    name=clean_name,
                    class_name=preset.code,
                    level=STARTING_LEVEL,
                    experience=STARTING_EXPERIENCE,
                    gold=STARTING_GOLD,
                    strength=preset.strength,
                    agility=preset.agility,
                    endurance=preset.endurance,
                    max_health=preset.max_health,
                    current_health=preset.max_health,
                    unspent_points=0,
                    equipped_weapon_id=None,
                    equipped_armor_id=None,
                    equipped_helmet_id=None,
                    equipped_accessory_id=None,
                    created_at=_now(),
                ),
            )
            potion = self.items.get_by_name(connection, STARTER_POTION_NAME)
            if potion is not None and potion.id is not None and character.id is not None:
                self.inventory.add_quantity(connection, character.id, potion.id, 1)
            logger.info("Utworzono postać %s (%s)", character.name, character.class_name)
            return character

    def add_experience(self, character_id: int, amount: int, connection) -> int:
        """Dolicza XP i awansuje tyle razy, ile pozwalają progi.

        Każdy poziom daje punkty rozwoju i niewielki przyrost zdrowia.
        Siła, zręczność i wytrzymałość rosną dopiero, gdy gracz wyda punkt.
        Ponowne wywołanie bez nowego doświadczenia nie nalicza awansu drugi raz,
        bo porównujemy łączne XP z progiem następnego poziomu.
        """
        if amount < 0:
            raise ValidationError("Doświadczenie nie może być ujemne.")

        character = self._require(connection, character_id)
        experience = character.experience + amount
        level = character.level
        max_health = character.max_health
        current_health = character.current_health
        unspent_points = character.unspent_points
        levels_gained = 0

        while level < MAX_LEVEL and experience >= cumulative_xp_for_level(level + 1):
            level += 1
            levels_gained += 1
            unspent_points += POINTS_PER_LEVEL
            max_health += LEVEL_HP
            current_health = min(max_health, current_health + LEVEL_HP)

        self.characters.update_progression(
            connection,
            character_id,
            level=level,
            experience=experience,
            strength=character.strength,
            agility=character.agility,
            endurance=character.endurance,
            max_health=max_health,
            current_health=current_health,
            unspent_points=unspent_points,
        )
        if levels_gained:
            logger.info("Postać %s awansowała na poziom %s", character_id, level)
        return levels_gained

    def grant_experience(self, character_id: int, amount: int) -> Character:
        with self.db.transaction() as connection:
            self.add_experience(character_id, amount, connection)
            self._sync_achievements(connection, character_id)
            return self._require(connection, character_id)

    def spend_point(self, character_id: int, stat: str) -> Character:
        """Wydaje jeden punkt rozwoju na siłę, zręczność albo wytrzymałość.

        Wytrzymałość podnosi też maksymalne i aktualne zdrowie. Dzięki temu
        żaden z trzech wyborów nie jest tylko ozdobą: siła i zręczność poprawiają
        szansę wyprawy, wytrzymałość pozwala przeżyć porażkę.
        """
        if stat not in SPENDABLE_STATS:
            raise ValidationError("Punkt można wydać na siłę, zręczność albo wytrzymałość.")
        with self.db.transaction() as connection:
            character = self._require(connection, character_id)
            if character.unspent_points < 1:
                raise ValidationError("Nie masz punktów rozwoju.")
            strength = character.strength
            agility = character.agility
            endurance = character.endurance
            max_health = character.max_health
            current_health = character.current_health
            if stat == "strength":
                strength += 1
            elif stat == "agility":
                agility += 1
            else:
                endurance += 1
                max_health += HP_PER_ENDURANCE_POINT
                current_health = min(max_health, current_health + HP_PER_ENDURANCE_POINT)
            self.characters.update_progression(
                connection,
                character_id,
                level=character.level,
                experience=character.experience,
                strength=strength,
                agility=agility,
                endurance=endurance,
                max_health=max_health,
                current_health=current_health,
                unspent_points=character.unspent_points - 1,
            )
            self._sync_achievements(connection, character_id)
            return self._require(connection, character_id)

    def rest(self, character_id: int) -> tuple[Character, int]:
        """Ognisko leczy połowę maksymalnego zdrowia, bez przekraczania limitu."""
        with self.db.transaction() as connection:
            character = self._require(connection, character_id)
            if character.current_health >= character.max_health:
                return character, 0
            heal = int(character.max_health * REST_HEAL_RATIO)
            new_health = min(character.max_health, character.current_health + heal)
            gained = new_health - character.current_health
            self.characters.set_health(connection, character_id, new_health)
            refreshed = self._require(connection, character_id)
            return refreshed, gained

    def build_profile(self, connection, character: Character) -> CharacterProfile:
        weapon = self._equipped(connection, character.equipped_weapon_id)
        armor = self._equipped(connection, character.equipped_armor_id)
        helmet = self._equipped(connection, character.equipped_helmet_id)
        accessory = self._equipped(connection, character.equipped_accessory_id)
        pieces = [item for item in (weapon, armor, helmet, accessory) if item is not None]
        threshold = cumulative_xp_for_level(character.level)
        return CharacterProfile(
            character=character,
            effective_strength=character.strength + sum(item.strength_bonus for item in pieces),
            effective_agility=character.agility + sum(item.agility_bonus for item in pieces),
            effective_endurance=character.endurance + sum(item.endurance_bonus for item in pieces),
            weapon=weapon,
            armor=armor,
            helmet=helmet,
            accessory=accessory,
            xp_into_level=character.experience - threshold,
            xp_for_next=xp_to_advance(character.level),
        )

    def _equipped(self, connection, item_id: int | None):
        if item_id is None:
            return None
        return self.items.get_by_id(connection, item_id)

    def _sync_achievements(self, connection, character_id: int) -> None:
        if self.achievements is not None:
            self.achievements.sync(connection, character_id)

    def _require(self, connection, character_id: int) -> Character:
        character = self.characters.get_by_id(connection, character_id)
        if character is None:
            raise NotFoundError("Nie znaleziono postaci.")
        return character

    @staticmethod
    def _validate_name(name: str) -> str:
        clean = " ".join(name.strip().split())
        if not clean:
            raise ValidationError("Podaj imię łowcy.")
        if not 2 <= len(clean) <= MAX_NAME_LENGTH:
            raise ValidationError("Imię musi mieć od 2 do 24 znaków.")
        if _NAME_PATTERN.fullmatch(clean) is None:
            raise ValidationError("Imię może zawierać litery, spacje i łączniki.")
        return clean

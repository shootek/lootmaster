"""Odczyt i zapis postaci."""

from __future__ import annotations

import sqlite3

from database.connection import execute, fetch_one
from models.character import Character


def _to_character(row: sqlite3.Row) -> Character:
    return Character(
        id=row["id"],
        name=row["name"],
        class_name=row["class_name"],
        level=row["level"],
        experience=row["experience"],
        gold=row["gold"],
        strength=row["strength"],
        agility=row["agility"],
        endurance=row["endurance"],
        max_health=row["max_health"],
        current_health=row["current_health"],
        unspent_points=row["unspent_points"],
        equipped_weapon_id=row["equipped_weapon_id"],
        equipped_armor_id=row["equipped_armor_id"],
        equipped_helmet_id=row["equipped_helmet_id"],
        equipped_accessory_id=row["equipped_accessory_id"],
        created_at=row["created_at"],
    )


class CharacterRepository:
    def get_active(self, connection: sqlite3.Connection) -> Character | None:
        row = fetch_one(
            connection,
            "SELECT * FROM characters ORDER BY id LIMIT 1",
        )
        return _to_character(row) if row else None

    def get_by_id(self, connection: sqlite3.Connection, character_id: int) -> Character | None:
        row = fetch_one(connection, "SELECT * FROM characters WHERE id = ?", (character_id,))
        return _to_character(row) if row else None

    def insert(self, connection: sqlite3.Connection, character: Character) -> Character:
        cursor = execute(
            connection,
            """
            INSERT INTO characters (
                name, class_name, level, experience, gold,
                strength, agility, endurance, max_health, current_health,
                unspent_points, equipped_weapon_id, equipped_armor_id,
                equipped_helmet_id, equipped_accessory_id, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                character.name,
                character.class_name,
                character.level,
                character.experience,
                character.gold,
                character.strength,
                character.agility,
                character.endurance,
                character.max_health,
                character.current_health,
                character.unspent_points,
                character.equipped_weapon_id,
                character.equipped_armor_id,
                character.equipped_helmet_id,
                character.equipped_accessory_id,
                character.created_at,
            ),
        )
        saved = self.get_by_id(connection, int(cursor.lastrowid))
        if saved is None:
            raise sqlite3.Error("Nie udało się odczytać nowej postaci.")
        return saved

    def delete(self, connection: sqlite3.Connection, character_id: int) -> None:
        execute(connection, "DELETE FROM characters WHERE id = ?", (character_id,))

    def change_gold(
        self, connection: sqlite3.Connection, character_id: int, delta: int
    ) -> bool:
        """Zmienia złoto. Zwraca False, gdy operacja zeszłaby poniżej zera."""
        cursor = execute(
            connection,
            """
            UPDATE characters
            SET gold = gold + ?
            WHERE id = ? AND gold + ? >= 0
            """,
            (delta, character_id, delta),
        )
        return cursor.rowcount > 0

    def set_health(self, connection: sqlite3.Connection, character_id: int, current_health: int) -> None:
        execute(
            connection,
            "UPDATE characters SET current_health = ? WHERE id = ?",
            (current_health, character_id),
        )

    def update_progression(
        self,
        connection: sqlite3.Connection,
        character_id: int,
        *,
        level: int,
        experience: int,
        strength: int,
        agility: int,
        endurance: int,
        max_health: int,
        current_health: int,
        unspent_points: int,
    ) -> None:
        # Jedno polecenie, żeby warunek current_health <= max_health był spełniony naraz.
        execute(
            connection,
            """
            UPDATE characters
            SET level = ?, experience = ?, strength = ?, agility = ?, endurance = ?,
                max_health = ?, current_health = ?, unspent_points = ?
            WHERE id = ?
            """,
            (
                level,
                experience,
                strength,
                agility,
                endurance,
                max_health,
                current_health,
                unspent_points,
                character_id,
            ),
        )

    def set_vitals(
        self,
        connection: sqlite3.Connection,
        character_id: int,
        max_health: int,
        current_health: int,
    ) -> None:
        """Zmienia sufit i aktualne zdrowie jednym poleceniem, żeby CHECK został spełniony."""
        execute(
            connection,
            """
            UPDATE characters
            SET max_health = ?, current_health = ?
            WHERE id = ?
            """,
            (max_health, current_health, character_id),
        )

    def set_equipped(
        self,
        connection: sqlite3.Connection,
        character_id: int,
        slot: str,
        item_id: int | None,
    ) -> None:
        columns = {
            "weapon": "equipped_weapon_id",
            "armor": "equipped_armor_id",
            "helmet": "equipped_helmet_id",
            "accessory": "equipped_accessory_id",
        }
        column = columns[slot]
        execute(
            connection,
            f"UPDATE characters SET {column} = ? WHERE id = ?",
            (item_id, character_id),
        )

    def set_equipped_weapon(
        self, connection: sqlite3.Connection, character_id: int, item_id: int | None
    ) -> None:
        execute(
            connection,
            "UPDATE characters SET equipped_weapon_id = ? WHERE id = ?",
            (item_id, character_id),
        )

    def set_equipped_armor(
        self, connection: sqlite3.Connection, character_id: int, item_id: int | None
    ) -> None:
        execute(
            connection,
            "UPDATE characters SET equipped_armor_id = ? WHERE id = ?",
            (item_id, character_id),
        )

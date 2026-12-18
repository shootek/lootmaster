"""Ekwipunek postaci. Przechowuje identyfikatory przedmiotów i ilości."""

from __future__ import annotations

import sqlite3

from database.connection import execute, fetch_all, fetch_one
from models.inventory import InventoryEntry
from repositories.item_repository import _to_item


class InventoryRepository:
    def get_quantity(
        self, connection: sqlite3.Connection, character_id: int, item_id: int
    ) -> int:
        row = fetch_one(
            connection,
            """
            SELECT quantity FROM inventory
            WHERE character_id = ? AND item_id = ?
            """,
            (character_id, item_id),
        )
        return int(row["quantity"]) if row else 0

    def list_for_character(
        self, connection: sqlite3.Connection, character_id: int
    ) -> list[InventoryEntry]:
        rows = fetch_all(
            connection,
            """
            SELECT
                i.id, i.name, i.description, i.category, i.rarity, i.price,
                i.strength_bonus, i.agility_bonus, i.endurance_bonus, i.heal_value, i.in_shop,
                inv.quantity AS quantity,
                CASE
                    WHEN c.equipped_weapon_id = i.id
                      OR c.equipped_armor_id = i.id
                      OR c.equipped_helmet_id = i.id
                      OR c.equipped_accessory_id = i.id THEN 1
                    ELSE 0
                END AS equipped
            FROM inventory AS inv
            JOIN items AS i ON i.id = inv.item_id
            JOIN characters AS c ON c.id = inv.character_id
            WHERE inv.character_id = ?
            ORDER BY i.name
            """,
            (character_id,),
        )
        entries: list[InventoryEntry] = []
        for row in rows:
            item = _to_item(row)
            entries.append(
                InventoryEntry(item=item, quantity=row["quantity"], equipped=bool(row["equipped"]))
            )
        return entries

    def add_quantity(
        self,
        connection: sqlite3.Connection,
        character_id: int,
        item_id: int,
        quantity: int,
    ) -> None:
        if quantity <= 0:
            raise ValueError("Ilość dodawanego przedmiotu musi być dodatnia.")
        execute(
            connection,
            """
            INSERT INTO inventory (character_id, item_id, quantity)
            VALUES (?, ?, ?)
            ON CONFLICT(character_id, item_id)
            DO UPDATE SET quantity = quantity + excluded.quantity
            """,
            (character_id, item_id, quantity),
        )

    def remove_quantity(
        self,
        connection: sqlite3.Connection,
        character_id: int,
        item_id: int,
        quantity: int,
    ) -> bool:
        """Zdejmuje sztuk z sakwy. Zwraca False, gdy brakuje przedmiotu."""
        if quantity <= 0:
            raise ValueError("Ilość zdejmowanego przedmiotu musi być dodatnia.")
        owned = self.get_quantity(connection, character_id, item_id)
        if owned < quantity:
            return False
        if owned == quantity:
            execute(
                connection,
                "DELETE FROM inventory WHERE character_id = ? AND item_id = ?",
                (character_id, item_id),
            )
        else:
            execute(
                connection,
                """
                UPDATE inventory
                SET quantity = quantity - ?
                WHERE character_id = ? AND item_id = ?
                """,
                (quantity, character_id, item_id),
            )
        return True

"""Katalog przedmiotów."""

from __future__ import annotations

import sqlite3

from database.connection import execute, fetch_all, fetch_one
from models.item import Item, ItemCategory, ItemRarity


def _to_item(row: sqlite3.Row) -> Item:
    return Item(
        id=row["id"],
        name=row["name"],
        description=row["description"],
        category=ItemCategory(row["category"]),
        rarity=ItemRarity(row["rarity"]),
        price=row["price"],
        strength_bonus=row["strength_bonus"],
        agility_bonus=row["agility_bonus"],
        endurance_bonus=row["endurance_bonus"],
        heal_value=row["heal_value"],
        in_shop=bool(row["in_shop"]),
    )


class ItemRepository:
    def count(self, connection: sqlite3.Connection) -> int:
        row = fetch_one(connection, "SELECT COUNT(*) AS total FROM items")
        return int(row["total"]) if row else 0

    def insert(self, connection: sqlite3.Connection, item: Item) -> Item:
        cursor = execute(
            connection,
            """
            INSERT INTO items (
                name, description, category, rarity, price,
                strength_bonus, agility_bonus, endurance_bonus, heal_value, in_shop
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                item.name,
                item.description,
                item.category.value,
                item.rarity.value,
                item.price,
                item.strength_bonus,
                item.agility_bonus,
                item.endurance_bonus,
                item.heal_value,
                1 if item.in_shop else 0,
            ),
        )
        saved = self.get_by_id(connection, int(cursor.lastrowid))
        if saved is None:
            raise sqlite3.Error("Nie udało się odczytać nowego przedmiotu.")
        return saved

    def get_by_id(self, connection: sqlite3.Connection, item_id: int) -> Item | None:
        row = fetch_one(connection, "SELECT * FROM items WHERE id = ?", (item_id,))
        return _to_item(row) if row else None

    def get_by_name(self, connection: sqlite3.Connection, name: str) -> Item | None:
        row = fetch_one(connection, "SELECT * FROM items WHERE name = ?", (name,))
        return _to_item(row) if row else None

    def list_all(self, connection: sqlite3.Connection) -> list[Item]:
        rows = fetch_all(connection, "SELECT * FROM items ORDER BY id")
        return [_to_item(row) for row in rows]

    def list_shop(self, connection: sqlite3.Connection) -> list[Item]:
        rows = fetch_all(
            connection,
            "SELECT * FROM items WHERE in_shop = 1 ORDER BY category, price, name",
        )
        return [_to_item(row) for row in rows]

    def list_materials(self, connection: sqlite3.Connection) -> list[Item]:
        rows = fetch_all(
            connection,
            "SELECT * FROM items WHERE category = ? ORDER BY id",
            (ItemCategory.MATERIAL.value,),
        )
        return [_to_item(row) for row in rows]

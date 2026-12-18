"""Katalog osiągnięć i odblokowania przypisane do postaci."""

from __future__ import annotations

import sqlite3

from database.connection import execute, fetch_all, fetch_one
from models.achievement import Achievement


class AchievementRepository:
    def count(self, connection: sqlite3.Connection) -> int:
        row = fetch_one(connection, "SELECT COUNT(*) AS total FROM achievements")
        return int(row["total"]) if row else 0

    def has_code(self, connection: sqlite3.Connection, code: str) -> bool:
        row = fetch_one(connection, "SELECT 1 AS found FROM achievements WHERE code = ?", (code,))
        return row is not None

    def insert(
        self, connection: sqlite3.Connection, code: str, name: str, description: str
    ) -> None:
        execute(
            connection,
            "INSERT INTO achievements (code, name, description) VALUES (?, ?, ?)",
            (code, name, description),
        )

    def list_for_character(self, connection: sqlite3.Connection, character_id: int) -> list[Achievement]:
        rows = fetch_all(
            connection,
            """
            SELECT
                a.code, a.name, a.description,
                CASE WHEN ca.character_id IS NULL THEN 0 ELSE 1 END AS unlocked,
                ca.unlocked_at AS unlocked_at
            FROM achievements AS a
            LEFT JOIN character_achievements AS ca
                ON ca.achievement_id = a.id AND ca.character_id = ?
            ORDER BY a.id
            """,
            (character_id,),
        )
        return [
            Achievement(
                code=row["code"],
                name=row["name"],
                description=row["description"],
                unlocked=bool(row["unlocked"]),
                unlocked_at=row["unlocked_at"],
            )
            for row in rows
        ]

    def unlocked_codes(self, connection: sqlite3.Connection, character_id: int) -> set[str]:
        rows = fetch_all(
            connection,
            """
            SELECT a.code AS code
            FROM character_achievements AS ca
            JOIN achievements AS a ON a.id = ca.achievement_id
            WHERE ca.character_id = ?
            """,
            (character_id,),
        )
        return {row["code"] for row in rows}

    def unlock(
        self, connection: sqlite3.Connection, character_id: int, code: str, unlocked_at: str
    ) -> None:
        execute(
            connection,
            """
            INSERT INTO character_achievements (character_id, achievement_id, unlocked_at)
            SELECT ?, id, ? FROM achievements WHERE code = ?
            """,
            (character_id, unlocked_at, code),
        )

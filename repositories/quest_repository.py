"""Tablica zleceń."""

from __future__ import annotations

import sqlite3

from database.connection import execute, fetch_all, fetch_one
from models.quest import Quest


def _to_quest(row: sqlite3.Row) -> Quest:
    return Quest(
        id=row["id"],
        name=row["name"],
        description=row["description"],
        difficulty=row["difficulty"],
        required_level=row["required_level"],
        gold_reward=row["gold_reward"],
        xp_reward=row["xp_reward"],
    )


class QuestRepository:
    def count(self, connection: sqlite3.Connection) -> int:
        row = fetch_one(connection, "SELECT COUNT(*) AS total FROM quests")
        return int(row["total"]) if row else 0

    def insert(self, connection: sqlite3.Connection, quest: Quest) -> Quest:
        cursor = execute(
            connection,
            """
            INSERT INTO quests (
                name, description, difficulty, required_level, gold_reward, xp_reward
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                quest.name,
                quest.description,
                quest.difficulty,
                quest.required_level,
                quest.gold_reward,
                quest.xp_reward,
            ),
        )
        saved = self.get_by_id(connection, int(cursor.lastrowid))
        if saved is None:
            raise sqlite3.Error("Nie udało się odczytać nowego zlecenia.")
        return saved

    def get_by_id(self, connection: sqlite3.Connection, quest_id: int) -> Quest | None:
        row = fetch_one(connection, "SELECT * FROM quests WHERE id = ?", (quest_id,))
        return _to_quest(row) if row else None

    def list_all(self, connection: sqlite3.Connection) -> list[Quest]:
        rows = fetch_all(connection, "SELECT * FROM quests ORDER BY difficulty, id")
        return [_to_quest(row) for row in rows]

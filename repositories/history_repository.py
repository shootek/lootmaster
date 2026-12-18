"""Historia wypraw i transakcji handlowych."""

from __future__ import annotations

import sqlite3

from database.connection import execute, fetch_all, fetch_one
from models.history import ExpeditionRecord, ExpeditionStats, TransactionRecord


class HistoryRepository:
    def add_expedition(
        self,
        connection: sqlite3.Connection,
        *,
        character_id: int,
        quest_id: int,
        success: bool,
        gold_gained: int,
        xp_gained: int,
        health_lost: int,
        item_reward_id: int | None,
        success_chance: int,
        created_at: str,
    ) -> None:
        execute(
            connection,
            """
            INSERT INTO expedition_history (
                character_id, quest_id, success, gold_gained, xp_gained, health_lost,
                item_reward_id, success_chance, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                character_id,
                quest_id,
                1 if success else 0,
                gold_gained,
                xp_gained,
                health_lost,
                item_reward_id,
                success_chance,
                created_at,
            ),
        )

    def add_transaction(
        self,
        connection: sqlite3.Connection,
        *,
        character_id: int,
        item_id: int,
        transaction_type: str,
        quantity: int,
        unit_price: int,
        total_price: int,
        created_at: str,
    ) -> None:
        execute(
            connection,
            """
            INSERT INTO transaction_history (
                character_id, item_id, transaction_type, quantity,
                unit_price, total_price, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                character_id,
                item_id,
                transaction_type,
                quantity,
                unit_price,
                total_price,
                created_at,
            ),
        )

    def list_expeditions(
        self, connection: sqlite3.Connection, character_id: int
    ) -> list[ExpeditionRecord]:
        rows = fetch_all(
            connection,
            """
            SELECT
                h.id, h.success, h.gold_gained, h.xp_gained, h.health_lost,
                h.success_chance, h.created_at, q.name AS quest_name, i.name AS item_name
            FROM expedition_history AS h
            JOIN quests AS q ON q.id = h.quest_id
            LEFT JOIN items AS i ON i.id = h.item_reward_id
            WHERE h.character_id = ?
            ORDER BY h.id DESC
            """,
            (character_id,),
        )
        return [
            ExpeditionRecord(
                id=row["id"],
                quest_name=row["quest_name"],
                success=bool(row["success"]),
                gold_gained=row["gold_gained"],
                xp_gained=row["xp_gained"],
                health_lost=row["health_lost"],
                reward_item_name=row["item_name"],
                success_chance=row["success_chance"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def list_transactions(
        self, connection: sqlite3.Connection, character_id: int
    ) -> list[TransactionRecord]:
        rows = fetch_all(
            connection,
            """
            SELECT
                t.id, t.transaction_type, t.quantity, t.unit_price,
                t.total_price, t.created_at, i.name AS item_name
            FROM transaction_history AS t
            JOIN items AS i ON i.id = t.item_id
            WHERE t.character_id = ?
            ORDER BY t.id DESC
            """,
            (character_id,),
        )
        return [
            TransactionRecord(
                id=row["id"],
                item_name=row["item_name"],
                transaction_type=row["transaction_type"],
                quantity=row["quantity"],
                unit_price=row["unit_price"],
                total_price=row["total_price"],
                created_at=row["created_at"],
            )
            for row in rows
        ]

    def stats(self, connection: sqlite3.Connection, character_id: int) -> ExpeditionStats:
        row = fetch_one(
            connection,
            """
            SELECT
                COUNT(*) AS completed,
                COALESCE(SUM(success), 0) AS successes,
                COALESCE(SUM(CASE WHEN success = 0 THEN 1 ELSE 0 END), 0) AS failures,
                COALESCE(SUM(gold_gained), 0) AS total_gold,
                COALESCE(SUM(xp_gained), 0) AS total_xp
            FROM expedition_history
            WHERE character_id = ?
            """,
            (character_id,),
        )
        hardest = fetch_one(
            connection,
            """
            SELECT COALESCE(MAX(q.difficulty), 0) AS hardest
            FROM expedition_history AS h
            JOIN quests AS q ON q.id = h.quest_id
            WHERE h.character_id = ? AND h.success = 1
            """,
            (character_id,),
        )
        if row is None:
            return ExpeditionStats(0, 0, 0, 0, 0, 0)
        return ExpeditionStats(
            completed=row["completed"],
            successes=row["successes"],
            failures=row["failures"],
            total_gold=row["total_gold"],
            total_xp=row["total_xp"],
            highest_success_difficulty=int(hardest["hardest"]) if hardest else 0,
        )

"""Wpisy historii wypraw, transakcji i zbiorcze statystyki."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ExpeditionRecord:
    id: int
    quest_name: str
    success: bool
    gold_gained: int
    xp_gained: int
    health_lost: int
    reward_item_name: str | None
    success_chance: int
    created_at: str


@dataclass
class TransactionRecord:
    id: int
    item_name: str
    transaction_type: str
    quantity: int
    unit_price: int
    total_price: int
    created_at: str


@dataclass
class ExpeditionStats:
    completed: int
    successes: int
    failures: int
    total_gold: int
    total_xp: int
    highest_success_difficulty: int

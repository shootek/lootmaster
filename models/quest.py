"""Zlecenie polowania wywieszone na tablicy."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Quest:
    id: int | None
    name: str
    description: str
    difficulty: int
    required_level: int
    gold_reward: int
    xp_reward: int

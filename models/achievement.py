"""Osiągnięcie odblokowane na stałe i zapisane przy postaci."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Achievement:
    code: str
    name: str
    description: str
    unlocked: bool
    unlocked_at: str | None = None

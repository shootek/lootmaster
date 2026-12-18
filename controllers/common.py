"""Wynik przekazany z kontrolera do widoku."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ActionResult:
    ok: bool
    message: str
    payload: object | None = None

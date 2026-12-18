"""Wspólna baza testowa. Każdy test dostaje własny plik SQLite."""

from __future__ import annotations

import logging

import pytest

from bootstrap import AppContext, build_context
from models.item import Item


@pytest.fixture(autouse=True)
def _quiet_logs() -> None:
    logger = logging.getLogger("lootmaster")
    logger.addHandler(logging.NullHandler())
    logger.setLevel(logging.CRITICAL)


@pytest.fixture
def world(tmp_path) -> AppContext:
    return build_context(tmp_path / "loot.db")


def item_by_name(world: AppContext, name: str) -> Item:
    with world.db.session() as connection:
        found = world.items.get_by_name(connection, name)
    assert found is not None and found.id is not None
    return found

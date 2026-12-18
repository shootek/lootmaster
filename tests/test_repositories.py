"""Trwałość SQLite: postać, ekwipunek, wyprawy i transakcje."""

import sqlite3

import pytest

from bootstrap import build_context
from models.character import CLASS_HUNTER, CLASS_WARRIOR
from tests.conftest import item_by_name
from tests.test_expedition import SequenceRng


def test_character_survives_a_new_connection(tmp_path) -> None:
    path = tmp_path / "loot.db"
    first = build_context(path)
    created = first.character_service.create_character("Mira", CLASS_HUNTER)

    second = build_context(path)
    loaded = second.character_service.get_active()
    assert loaded is not None
    assert loaded.id == created.id
    assert loaded.name == "Mira"
    assert loaded.class_name == CLASS_HUNTER
    assert loaded.agility == 13
    assert loaded.gold == 100
    assert loaded.current_health == 90


def test_inventory_survives_a_new_connection(tmp_path) -> None:
    path = tmp_path / "loot.db"
    first = build_context(path)
    hero = first.character_service.create_character("Mira", CLASS_HUNTER)
    sword = item_by_name(first, "Krótki łuk")
    first.inventory_service.add_item(hero.id, sword.id, 1)
    first.inventory_service.equip(hero.id, sword.id)

    second = build_context(path)
    loaded = second.character_service.get_profile()
    assert loaded is not None
    assert loaded.weapon is not None
    assert loaded.weapon.name == "Krótki łuk"
    assert loaded.effective_agility == 15
    names = [entry.item.name for entry in second.inventory_service.list_items(hero.id)]
    assert "Krótki łuk" in names
    assert "Mikstura leczenia" in names


def test_expedition_and_transaction_history_are_stored(tmp_path) -> None:
    path = tmp_path / "loot.db"
    first = build_context(path)
    hero = first.character_service.create_character("Rovan", CLASS_WARRIOR)
    sword = item_by_name(first, "Zardzewiały miecz")
    first.shop_service.buy(hero.id, sword.id)
    seeded = build_context(path, rng=SequenceRng([1, 100]))
    rats = next(quest for quest in seeded.expedition_service.list_quests() if quest.name == "Szczury w piwnicy")
    seeded.expedition_service.embark(hero.id, rats.id)

    third = build_context(path)
    expeditions = third.expedition_service.list_history(hero.id)
    transactions = third.shop_service.list_transactions(hero.id)
    assert len(expeditions) == 1
    assert expeditions[0].quest_name == "Szczury w piwnicy"
    assert expeditions[0].success is True
    assert expeditions[0].gold_gained == 30
    assert expeditions[0].created_at
    assert len(transactions) == 1
    assert transactions[0].transaction_type == "KUPNO"
    assert transactions[0].item_name == "Zardzewiały miecz"
    assert transactions[0].created_at


def test_foreign_keys_reject_inventory_without_a_character(world) -> None:
    sword = item_by_name(world, "Zardzewiały miecz")
    with world.db.transaction() as connection:
        with pytest.raises(sqlite3.IntegrityError):
            connection.execute(
                "INSERT INTO inventory (character_id, item_id, quantity) VALUES (?, ?, ?)",
                (999, sword.id, 1),
            )


def test_catalog_is_not_duplicated_when_database_opens_again(tmp_path) -> None:
    path = tmp_path / "loot.db"
    build_context(path)
    again = build_context(path)
    with again.db.session() as connection:
        assert again.items.count(connection) == 25
        assert again.quests.count(connection) == 5

"""Migracja starej bazy, osiągnięcia, eksport i trudność z historii."""

import json
import sqlite3

from bootstrap import build_context
from models.character import CLASS_WARRIOR
from services.exceptions import EquippedItemError
from tests.conftest import item_by_name
from tests.test_expedition import SequenceRng


def test_old_database_keeps_the_hero_and_gains_the_new_catalog(tmp_path) -> None:
    path = tmp_path / "old.db"
    connection = sqlite3.connect(path)
    connection.executescript(
        """
        CREATE TABLE items (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL,
            category TEXT NOT NULL CHECK (category IN ('BRON', 'ZBROJA', 'MIKSTURA', 'MATERIAL')),
            rarity TEXT NOT NULL CHECK (rarity IN ('ZWYKLY', 'RZADKI', 'EPICKI', 'LEGENDARNY')),
            price INTEGER NOT NULL CHECK (price >= 0),
            strength_bonus INTEGER NOT NULL DEFAULT 0,
            agility_bonus INTEGER NOT NULL DEFAULT 0,
            endurance_bonus INTEGER NOT NULL DEFAULT 0,
            heal_value INTEGER NOT NULL DEFAULT 0,
            in_shop INTEGER NOT NULL DEFAULT 1
        );
        CREATE TABLE characters (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            class_name TEXT NOT NULL,
            level INTEGER NOT NULL,
            experience INTEGER NOT NULL,
            gold INTEGER NOT NULL,
            strength INTEGER NOT NULL,
            agility INTEGER NOT NULL,
            endurance INTEGER NOT NULL,
            max_health INTEGER NOT NULL,
            current_health INTEGER NOT NULL,
            equipped_weapon_id INTEGER,
            equipped_armor_id INTEGER,
            created_at TEXT NOT NULL
        );
        INSERT INTO items (name, description, category, rarity, price, strength_bonus)
        VALUES ('Zardzewiały miecz', 'Stary, ale nadal tnie.', 'BRON', 'ZWYKLY', 40, 2);
        INSERT INTO characters (
            name, class_name, level, experience, gold,
            strength, agility, endurance, max_health, current_health, created_at
        ) VALUES ('Stary', 'WOJOWNIK', 2, 100, 40, 12, 7, 12, 120, 80, '2020-01-01');
        """
    )
    connection.commit()
    connection.close()

    world = build_context(path)
    hero = world.character_service.get_active()
    assert hero is not None
    assert hero.name == "Stary"
    assert hero.gold == 40
    assert hero.level == 2
    assert hero.unspent_points == 0
    assert hero.current_health == 80
    assert item_by_name(world, "Pierścień siły").category.value == "AKCESORIUM"
    assert item_by_name(world, "Tasak karczmarza").rarity.value == "NIEZWYKLY"
    with world.db.session() as fresh:
        assert world.items.count(fresh) == 25
        assert len(world.achievement_service.list_for(fresh, hero.id)) == 6


def test_achievements_unlock_from_stored_actions(tmp_path) -> None:
    world = build_context(tmp_path / "loot.db", rng=SequenceRng([100, 1, 100]))
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    sword = item_by_name(world, "Zardzewiały miecz")
    world.shop_service.buy(hero.id, sword.id)

    names = _unlocked(world, hero.id)
    assert "Kupiec" in names

    rats = next(quest for quest in world.expedition_service.list_quests() if quest.name == "Szczury w piwnicy")
    world.expedition_service.embark(hero.id, rats.id)
    assert "Blizna" in _unlocked(world, hero.id)

    world.expedition_service.embark(hero.id, rats.id)
    assert "Pierwsza krew" in _unlocked(world, hero.id)

    world.character_service.grant_experience(hero.id, 300)
    assert "Weteran" in _unlocked(world, hero.id)


def test_equipped_helmet_cannot_be_sold(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    hood = item_by_name(world, "Skórzany kaptur")
    world.inventory_service.add_item(hero.id, hood.id)
    world.inventory_service.equip(hero.id, hood.id)

    try:
        world.shop_service.sell(hero.id, hood.id)
        raised = False
    except EquippedItemError:
        raised = True
    assert raised
    assert world.character_service.get_active().gold == 100
    assert world.character_service.get_profile(hero.id).helmet is not None


def test_statistics_ignore_failed_quests_when_measuring_difficulty(tmp_path) -> None:
    world = build_context(tmp_path / "loot.db", rng=SequenceRng([1, 100, 100]))
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    world.character_service.grant_experience(hero.id, 100)
    rats = next(quest for quest in world.expedition_service.list_quests() if quest.name == "Szczury w piwnicy")
    ghoul = next(quest for quest in world.expedition_service.list_quests() if quest.name == "Ghul na cmentarzu")

    world.expedition_service.embark(hero.id, rats.id)
    world.expedition_service.embark(hero.id, ghoul.id)
    stats = world.expedition_service.statistics(hero.id)
    assert stats.successes == 1
    assert stats.failures == 1
    assert stats.highest_success_difficulty == 1


def test_export_and_backup_write_files(tmp_path) -> None:
    world = build_context(tmp_path / "loot.db")
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    exported = world.archive_service.export_character(hero.id, tmp_path / "karta.json")
    payload = json.loads(exported.read_text(encoding="utf-8"))
    assert payload["name"] == "Rovan"
    assert payload["class"] == "Wojownik"
    assert payload["expeditions"]["levels_gained"] == 0

    backup = world.archive_service.backup_database()
    assert backup.exists()
    assert backup.stat().st_size > 0


def _unlocked(world, character_id: int) -> set[str]:
    with world.db.session() as connection:
        achievements = world.achievement_service.list_for(connection, character_id)
    return {item.name for item in achievements if item.unlocked}

"""Wyprawy: szansa, nagrody, porażka i blokady."""

import random

import pytest

from bootstrap import build_context
from models.character import CLASS_WARRIOR
from services.exceptions import CharacterIncapacitatedError, InsufficientLevelError
from services.expedition_service import calculate_health_loss, calculate_success_chance


class SequenceRng(random.Random):
    """Zwraca zaplanowane rzuty, żeby test nie zależał od losu."""

    def __init__(self, rolls: list[int]) -> None:
        super().__init__(0)
        self.rolls = list(rolls)

    def randint(self, a: int, b: int) -> int:
        if not self.rolls:
            raise AssertionError("Test zużył wszystkie zaplanowane rzuty.")
        return self.rolls.pop(0)


def _quest(world, name: str):
    quests = {quest.name: quest for quest in world.expedition_service.list_quests()}
    return quests[name]


def test_success_chance_uses_the_required_formula_and_clamp() -> None:
    assert calculate_success_chance(strength=12, agility=7, difficulty=1, endurance=12) == 89
    assert calculate_success_chance(strength=10, agility=10, difficulty=5, endurance=10) == 53
    assert calculate_success_chance(strength=40, agility=40, difficulty=1, endurance=40) == 95
    assert calculate_success_chance(strength=0, agility=0, difficulty=10, endurance=0) == 5


def test_health_loss_respects_endurance_and_never_goes_below_zero() -> None:
    assert calculate_health_loss(difficulty=1, endurance=12, current_health=120) == 5
    assert calculate_health_loss(difficulty=1, endurance=12, current_health=3) == 3
    assert calculate_health_loss(difficulty=5, endurance=10, current_health=100) == 65


def test_low_level_quest_is_blocked_and_not_recorded(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    demon = _quest(world, "Demon z przeklętej puszczy")

    with pytest.raises(InsufficientLevelError):
        world.expedition_service.embark(hero.id, demon.id)
    assert world.expedition_service.list_history(hero.id) == []
    assert world.character_service.get_active().gold == 100


def test_successful_expedition_grants_rewards(tmp_path) -> None:
    world = build_context(tmp_path / "loot.db", rng=SequenceRng([1, 100]))
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    rats = _quest(world, "Szczury w piwnicy")

    result = world.expedition_service.embark(hero.id, rats.id)
    fresh = world.character_service.get_active()

    assert result.success is True
    assert result.success_chance == 89
    assert result.gold_gained == 30
    assert result.xp_gained == 25
    assert result.health_lost == 0
    assert result.reward_item_name is None
    assert fresh.gold == 130
    assert fresh.experience == 25
    assert fresh.level == 1
    assert fresh.current_health == 120

    history = world.expedition_service.list_history(hero.id)
    stats = world.expedition_service.statistics(hero.id)
    assert len(history) == 1
    assert history[0].success is True
    assert stats.completed == 1
    assert stats.successes == 1
    assert stats.failures == 0
    assert stats.total_gold == 30
    assert stats.total_xp == 25


def test_failed_expedition_wounds_without_reward(tmp_path) -> None:
    world = build_context(tmp_path / "loot.db", rng=SequenceRng([100]))
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    rats = _quest(world, "Szczury w piwnicy")

    result = world.expedition_service.embark(hero.id, rats.id)
    fresh = world.character_service.get_active()

    assert result.success is False
    assert result.gold_gained == 0
    assert result.xp_gained == 0
    assert result.health_lost == 5
    assert fresh.gold == 100
    assert fresh.experience == 0
    assert fresh.current_health == 115

    stats = world.expedition_service.statistics(hero.id)
    assert stats.failures == 1
    assert stats.total_gold == 0


def test_failure_cannot_reduce_health_below_zero(tmp_path) -> None:
    world = build_context(tmp_path / "loot.db", rng=SequenceRng([100]))
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    with world.db.transaction() as connection:
        world.characters.set_health(connection, hero.id, 3)

    result = world.expedition_service.embark(hero.id, _quest(world, "Szczury w piwnicy").id)
    assert result.health_lost == 3
    assert world.character_service.get_active().current_health == 0


def test_zero_health_blocks_expeditions(tmp_path) -> None:
    world = build_context(tmp_path / "loot.db", rng=SequenceRng([1]))
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    with world.db.transaction() as connection:
        world.characters.set_health(connection, hero.id, 0)

    with pytest.raises(CharacterIncapacitatedError):
        world.expedition_service.embark(hero.id, _quest(world, "Szczury w piwnicy").id)
    assert world.expedition_service.list_history(hero.id) == []


def test_success_can_drop_a_material(tmp_path) -> None:
    world = build_context(tmp_path / "loot.db", rng=SequenceRng([1, 1, 0]))
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    result = world.expedition_service.embark(hero.id, _quest(world, "Szczury w piwnicy").id)

    assert result.reward_item_name == "Kieł ghula"
    names = [entry.item.name for entry in world.inventory_service.list_items(hero.id)]
    assert "Kieł ghula" in names


def test_equipment_changes_success_chance(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    sword = next(item for item in world.shop_service.list_offers() if item.name == "Zardzewiały miecz")
    world.shop_service.buy(hero.id, sword.id)
    world.inventory_service.equip(hero.id, sword.id)
    rats = _quest(world, "Szczury w piwnicy")

    preview = world.expedition_service.preview(hero.id, rats.id)
    assert preview.blocked_reason is None
    assert preview.chance == 93

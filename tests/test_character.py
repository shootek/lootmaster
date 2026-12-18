"""Postać: klasy, doświadczenie i awanse."""

import pytest

from models.character import CLASS_HUNTER, CLASS_WARRIOR, CLASS_WITCHER, cumulative_xp_for_level
from services.exceptions import ValidationError


def test_create_warrior_has_starting_values(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)

    assert hero.name == "Rovan"
    assert hero.class_name == CLASS_WARRIOR
    assert hero.level == 1
    assert hero.experience == 0
    assert hero.gold == 100
    assert hero.strength == 12
    assert hero.agility == 7
    assert hero.endurance == 12
    assert hero.max_health == 120
    assert hero.current_health == 120
    assert hero.id is not None


def test_class_choice_sets_hunter_and_witcher_stats(world) -> None:
    hunter = world.character_service.create_character("Mira", CLASS_HUNTER)
    assert (hunter.strength, hunter.agility, hunter.endurance, hunter.max_health) == (8, 13, 9, 90)

    witcher = world.character_service.create_character("Vesemir", CLASS_WITCHER)
    assert (witcher.strength, witcher.agility, witcher.endurance, witcher.max_health) == (10, 10, 10, 100)
    assert world.character_service.get_active().id == witcher.id
    assert world.character_service.get_active().name == "Vesemir"


def test_new_character_receives_a_healing_potion(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    entries = world.inventory_service.list_items(hero.id)
    assert len(entries) == 1
    assert entries[0].item.name == "Mikstura leczenia"
    assert entries[0].quantity == 1


def test_invalid_name_and_class_are_rejected(world) -> None:
    with pytest.raises(ValidationError):
        world.character_service.create_character("  ", CLASS_WARRIOR)
    with pytest.raises(ValidationError):
        world.character_service.create_character("A", CLASS_WARRIOR)
    with pytest.raises(ValidationError):
        world.character_service.create_character("Rovan", "MAG")
    assert world.character_service.get_active() is None


def test_experience_levels_once_and_is_not_applied_again(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    updated = world.character_service.grant_experience(hero.id, 100)

    assert updated.level == 2
    assert updated.experience == 100
    assert updated.strength == 12
    assert updated.agility == 7
    assert updated.endurance == 12
    assert updated.unspent_points == 2
    assert updated.max_health == 126
    assert updated.current_health == 126

    again = world.character_service.grant_experience(hero.id, 0)
    assert again.level == 2
    assert again.strength == 12
    assert again.unspent_points == 2
    assert again.max_health == 126


def test_large_experience_gain_advances_several_levels_once_each(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    assert cumulative_xp_for_level(3) == 300

    updated = world.character_service.grant_experience(hero.id, 300)
    assert updated.level == 3
    assert updated.experience == 300
    assert updated.strength == 12
    assert updated.endurance == 12
    assert updated.unspent_points == 4
    assert updated.max_health == 132
    assert updated.current_health == 132

    # Próg poziomu 4 to 600 XP łącznie. 300 nie wystarcza, więc nie ma czwartego awansu.
    assert cumulative_xp_for_level(4) == 600


def test_negative_experience_is_rejected(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    with pytest.raises(ValidationError):
        world.character_service.grant_experience(hero.id, -5)
    assert world.character_service.get_active().experience == 0


def test_rest_heals_half_and_does_nothing_at_full_health(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    with world.db.transaction() as connection:
        world.characters.set_health(connection, hero.id, 0)

    rested, healed = world.character_service.rest(hero.id)
    assert healed == 60
    assert rested.current_health == 60

    rested_again, healed_again = world.character_service.rest(hero.id)
    assert healed_again == 60
    assert rested_again.current_health == 120

    full, nothing = world.character_service.rest(hero.id)
    assert nothing == 0
    assert full.current_health == 120


def test_points_raise_a_chosen_stat_and_endurance_raises_health(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    world.character_service.grant_experience(hero.id, 100)

    with pytest.raises(ValidationError):
        world.character_service.spend_point(hero.id, "magic")

    stronger = world.character_service.spend_point(hero.id, "strength")
    assert stronger.strength == 13
    assert stronger.unspent_points == 1
    assert stronger.max_health == 126

    tougher = world.character_service.spend_point(hero.id, "endurance")
    assert tougher.endurance == 13
    assert tougher.unspent_points == 0
    assert tougher.max_health == 131
    assert tougher.current_health == 131

    with pytest.raises(ValidationError):
        world.character_service.spend_point(hero.id, "agility")

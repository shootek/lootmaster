"""Ekwipunek: ilości, wyposażenie i mikstury."""

import pytest

from models.character import CLASS_WARRIOR
from services.exceptions import ItemNotOwnedError, ValidationError
from tests.conftest import item_by_name


def test_add_and_remove_item(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    fang = item_by_name(world, "Kieł ghula")

    world.inventory_service.add_item(hero.id, fang.id, 2)
    entries = {entry.item.name: entry.quantity for entry in world.inventory_service.list_items(hero.id)}
    assert entries["Kieł ghula"] == 2

    world.inventory_service.remove_item(hero.id, fang.id, 1)
    entries = {entry.item.name: entry.quantity for entry in world.inventory_service.list_items(hero.id)}
    assert entries["Kieł ghula"] == 1

    world.inventory_service.remove_item(hero.id, fang.id, 1)
    names = [entry.item.name for entry in world.inventory_service.list_items(hero.id)]
    assert "Kieł ghula" not in names


def test_quantity_cannot_drop_below_zero(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    fang = item_by_name(world, "Kieł ghula")
    world.inventory_service.add_item(hero.id, fang.id, 1)

    with pytest.raises(ItemNotOwnedError):
        world.inventory_service.remove_item(hero.id, fang.id, 2)
    assert world.inventory_service.list_items(hero.id, category="MATERIAL")[0].quantity == 1


def test_filter_and_sort(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    sword = item_by_name(world, "Zardzewiały miecz")
    mail = item_by_name(world, "Kolczuga")
    world.inventory_service.add_item(hero.id, sword.id)
    world.inventory_service.add_item(hero.id, mail.id)

    weapons = world.inventory_service.list_items(hero.id, category="BRON")
    assert [entry.item.name for entry in weapons] == ["Zardzewiały miecz"]

    by_price = world.inventory_service.list_items(hero.id, sort_by="price")
    prices = [entry.item.price for entry in by_price]
    assert prices == sorted(prices)


def test_equip_weapon_and_armor_changes_effective_stats(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    sword = item_by_name(world, "Zardzewiały miecz")
    armor = item_by_name(world, "Skórzana kurta")
    world.inventory_service.add_item(hero.id, sword.id)
    world.inventory_service.add_item(hero.id, armor.id)

    world.inventory_service.equip(hero.id, sword.id)
    world.inventory_service.equip(hero.id, armor.id)
    profile = world.character_service.get_profile(hero.id)

    assert profile.character.equipped_weapon_id == sword.id
    assert profile.character.equipped_armor_id == armor.id
    assert profile.effective_strength == 14
    assert profile.effective_endurance == 14
    assert profile.character.strength == 12

    world.inventory_service.unequip(hero.id, "weapon")
    world.inventory_service.unequip(hero.id, "armor")
    bare = world.character_service.get_profile(hero.id)
    assert bare.effective_strength == 12
    assert bare.effective_endurance == 12
    assert bare.weapon is None


def test_cannot_equip_missing_item_or_potion(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    sword = item_by_name(world, "Zardzewiały miecz")
    potion = item_by_name(world, "Mikstura leczenia")

    with pytest.raises(ItemNotOwnedError):
        world.inventory_service.equip(hero.id, sword.id)
    with pytest.raises(ValidationError):
        world.inventory_service.equip(hero.id, potion.id)
    assert world.character_service.get_active().equipped_weapon_id is None


def test_potion_heals_up_to_maximum_and_is_consumed(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    potion = item_by_name(world, "Mikstura leczenia")

    with pytest.raises(ValidationError):
        world.inventory_service.use_potion(hero.id, potion.id)
    assert world.inventory_service.list_items(hero.id)[0].quantity == 1

    with world.db.transaction() as connection:
        world.characters.set_health(connection, hero.id, 100)
    healed = world.inventory_service.use_potion(hero.id, potion.id)
    assert healed == 20
    assert world.character_service.get_active().current_health == 120
    assert all(entry.item.id != potion.id for entry in world.inventory_service.list_items(hero.id))


def test_potion_does_not_heal_more_than_its_value(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    potion = item_by_name(world, "Mikstura leczenia")
    with world.db.transaction() as connection:
        world.characters.set_health(connection, hero.id, 40)

    healed = world.inventory_service.use_potion(hero.id, potion.id)
    assert healed == 30
    assert world.character_service.get_active().current_health == 70


def test_helmet_and_accessory_use_separate_slots_and_change_health(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    hood = item_by_name(world, "Skórzany kaptur")
    helm = item_by_name(world, "Kapalin wartownika")
    ring = item_by_name(world, "Pierścień siły")
    world.inventory_service.add_item(hero.id, hood.id)
    world.inventory_service.add_item(hero.id, helm.id)
    world.inventory_service.add_item(hero.id, ring.id)

    world.inventory_service.equip(hero.id, hood.id)
    world.inventory_service.equip(hero.id, ring.id)
    profile = world.character_service.get_profile(hero.id)
    assert profile.helmet is not None and profile.helmet.name == "Skórzany kaptur"
    assert profile.accessory is not None and profile.accessory.name == "Pierścień siły"
    assert profile.effective_strength == 13
    assert profile.effective_endurance == 13
    assert profile.character.max_health == 123

    world.inventory_service.equip(hero.id, helm.id)
    replaced = world.character_service.get_profile(hero.id)
    assert replaced.character.equipped_helmet_id == helm.id
    assert replaced.character.max_health == 126

    world.inventory_service.unequip(hero.id, "helmet")
    world.inventory_service.unequip(hero.id, "accessory")
    bare = world.character_service.get_active()
    assert bare.equipped_helmet_id is None
    assert bare.equipped_accessory_id is None
    assert bare.max_health == 120

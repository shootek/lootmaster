"""Sklep: kupno, sprzedaż i atomowość transakcji."""

import pytest

from models.character import CLASS_WARRIOR
from services.exceptions import EquippedItemError, ItemNotOwnedError, NotEnoughGoldError
from services.shop_service import sell_unit_price
from tests.conftest import item_by_name


def test_buy_moves_gold_item_and_history_together(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    sword = item_by_name(world, "Zardzewiały miecz")

    updated = world.shop_service.buy(hero.id, sword.id)
    assert updated.gold == 60
    owned = {entry.item.id: entry.quantity for entry in world.inventory_service.list_items(hero.id)}
    assert owned[sword.id] == 1

    transactions = world.shop_service.list_transactions(hero.id)
    assert len(transactions) == 1
    assert transactions[0].transaction_type == "KUPNO"
    assert transactions[0].total_price == 40
    assert transactions[0].item_name == "Zardzewiały miecz"


def test_cannot_buy_without_enough_gold(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    sword = item_by_name(world, "Zardzewiały miecz")
    with world.db.transaction() as connection:
        assert world.characters.change_gold(connection, hero.id, -100)

    with pytest.raises(NotEnoughGoldError, match="Nie masz wystarczającej ilości złota"):
        world.shop_service.buy(hero.id, sword.id)

    fresh = world.character_service.get_active()
    assert fresh.gold == 0
    assert all(entry.item.id != sword.id for entry in world.inventory_service.list_items(hero.id))
    assert world.shop_service.list_transactions(hero.id) == []


def test_sell_returns_half_price_and_removes_item(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    potion = item_by_name(world, "Mikstura leczenia")
    assert sell_unit_price(potion.price) == 12

    updated = world.shop_service.sell(hero.id, potion.id)
    assert updated.gold == 112
    assert world.inventory_service.list_items(hero.id) == []
    transactions = world.shop_service.list_transactions(hero.id)
    assert transactions[0].transaction_type == "SPRZEDAZ"
    assert transactions[0].unit_price == 12
    assert transactions[0].total_price == 12


def test_cannot_sell_item_that_is_not_owned(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    sword = item_by_name(world, "Zardzewiały miecz")

    with pytest.raises(ItemNotOwnedError, match="nie posiada"):
        world.shop_service.sell(hero.id, sword.id)
    assert world.character_service.get_active().gold == 100


def test_cannot_sell_equipped_item(world) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    sword = item_by_name(world, "Zardzewiały miecz")
    world.shop_service.buy(hero.id, sword.id)
    world.inventory_service.equip(hero.id, sword.id)

    with pytest.raises(EquippedItemError, match="wyposażonego"):
        world.shop_service.sell(hero.id, sword.id)

    fresh = world.character_service.get_active()
    assert fresh.gold == 60
    assert fresh.equipped_weapon_id == sword.id
    assert any(entry.item.id == sword.id for entry in world.inventory_service.list_items(hero.id))


def test_failed_buy_rolls_back_gold_and_inventory(world, monkeypatch) -> None:
    hero = world.character_service.create_character("Rovan", CLASS_WARRIOR)
    sword = item_by_name(world, "Zardzewiały miecz")

    def boom(*args, **kwargs):
        raise RuntimeError("dysk")

    monkeypatch.setattr(world.history, "add_transaction", boom)
    with pytest.raises(RuntimeError):
        world.shop_service.buy(hero.id, sword.id)

    fresh = world.character_service.get_active()
    assert fresh.gold == 100
    assert all(entry.item.id != sword.id for entry in world.inventory_service.list_items(hero.id))

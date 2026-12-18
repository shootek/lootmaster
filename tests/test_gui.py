"""Przejście przez interfejs graficzny: postać, ekrany, zakup, wyprawa i odświeżanie różnicowe."""

from __future__ import annotations

import random
import time
import tkinter as tk

import pytest

from main_gui import build_gui
from models.character import CLASS_WITCHER


class SequenceRng(random.Random):
    def __init__(self, rolls: list[int]) -> None:
        super().__init__(0)
        self.rolls = list(rolls)

    def randint(self, a: int, b: int) -> int:
        if not self.rolls:
            raise AssertionError("Test zużył wszystkie zaplanowane rzuty.")
        return self.rolls.pop(0)


def pump(app, ms: int = 450) -> None:
    end = time.perf_counter() + ms / 1000
    while time.perf_counter() < end:
        app.update()
        time.sleep(0.005)


@pytest.fixture
def gui(tmp_path):
    try:
        app = build_gui(tmp_path / "gui.db", rng=SequenceRng([1, 100]), animations=False)
    except tk.TclError as error:  # brak ekranu (np. CI bez X)
        pytest.skip(f"Tk niedostępne: {error}")
    app.withdraw()
    yield app
    app.destroy()


def test_full_walk_through_the_graphical_interface(gui) -> None:
    from gui.screens.character import CharacterScreen
    from gui.screens.history import HistoryScreen
    from gui.screens.inventory import InventoryScreen
    from gui.screens.menu import GameMenuScreen
    from gui.screens.quests import QuestScreen
    from gui.screens.shop import ShopScreen
    from gui.screens.stats import StatsScreen
    from gui.screens.title import CreateCharacterScreen

    app = gui
    pump(app)
    assert app.screen.continue_btn.disabled

    app.screen.new_game()
    pump(app)
    create = app.screen
    assert isinstance(create, CreateCharacterScreen)
    create.name_var.set("Rovan")
    create.pick(CLASS_WITCHER)
    create.create()
    pump(app)
    assert isinstance(app.screen, GameMenuScreen)
    assert app.store.snapshot.name == "Rovan"
    assert app.store.snapshot.gold == 100

    # sklep: kupno przez okno potwierdzenia
    app.screen.open_shop()
    pump(app)
    shop = app.screen
    assert isinstance(shop, ShopScreen)
    assert len(shop.buy_table) > 0
    cheapest = min(shop.offers.values(), key=lambda item: item.price)
    shop.buy_table.select(str(cheapest.id))
    shop.ask_buy()
    pump(app)
    dialog = app.modals[-1]
    dialog._answer(True)
    pump(app)
    assert app.store.snapshot.gold == 100 - cheapest.price
    assert str(cheapest.id) in shop.sell_items
    app.pop()
    pump(app)

    # wyprawa: rzut 1 = sukces
    app.screen.open_quests()
    pump(app)
    quests = app.screen
    assert isinstance(quests, QuestScreen)
    quests.embark()
    pump(app)
    app.modals[-1]._answer(True)
    pump(app)
    outcome = app.modals[-1]
    assert outcome.result.success
    outcome.cancel()  # pierwsze Escape kończy animację (wyłączoną), drugie zamyka
    if app.modals:
        app.modals[-1].cancel()
    pump(app)
    assert app.store.snapshot.gold > 100 - cheapest.price

    app.pop()
    pump(app)
    for opener, cls in (
        ("open_character", CharacterScreen),
        ("open_inventory", InventoryScreen),
        ("open_history", HistoryScreen),
        ("open_stats", StatsScreen),
    ):
        getattr(app.screen, opener)()
        pump(app)
        assert isinstance(app.screen, cls)
        app.pop()
        pump(app)
    assert isinstance(app.screen, GameMenuScreen)


def test_table_updates_only_changed_rows(gui) -> None:
    from gui.widgets import Column, Row, Table

    table = Table(gui, [Column("a", "A"), Column("b", "B")])
    table.set_rows([Row("1", ("x", "1")), Row("2", ("y", "2"))])
    calls: list[tuple] = []
    original = table.tree.item

    def spy(item, *args, **kwargs):
        if kwargs.get("values") is not None:
            calls.append((item, kwargs["values"]))
        return original(item, *args, **kwargs)

    table.tree.item = spy  # type: ignore[method-assign]
    table.set_rows([Row("1", ("x", "1")), Row("2", ("y", "3"))])
    assert calls == [("2", ("y", "3"))]


def test_store_reports_only_changed_fields(gui) -> None:
    gui.controllers.character.create("Ilse", CLASS_WITCHER)
    gui.store.refresh()
    seen: list[frozenset[str]] = []
    gui.store.subscribe(lambda _o, _n, changed: seen.append(changed))
    gui.controllers.character.save()
    assert gui.store.refresh() == frozenset()
    assert seen == []

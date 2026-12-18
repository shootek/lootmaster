"""Przejście przez interfejs: postać, ekrany, zakup i wyprawa."""

import asyncio
import random

from textual.widgets import Button, DataTable, Input, Select

from main import build_app
from models.character import CLASS_WITCHER


class SequenceRng(random.Random):
    def __init__(self, rolls: list[int]) -> None:
        super().__init__(0)
        self.rolls = list(rolls)

    def randint(self, a: int, b: int) -> int:
        if not self.rolls:
            raise AssertionError("Test zużył wszystkie zaplanowane rzuty.")
        return self.rolls.pop(0)


def _press(pilot, selector: str) -> None:
    pilot.app.screen.query_one(selector, Button).press()


def test_player_can_create_a_character_and_use_every_screen(tmp_path) -> None:
    asyncio.run(_walk_through_the_interface(tmp_path))


async def _walk_through_the_interface(tmp_path) -> None:
    path = tmp_path / "ui.db"
    app = build_app(path, rng=SequenceRng([1, 100]))

    async with app.run_test(size=(120, 40)) as pilot:
        await pilot.pause()
        assert app.screen.query_one("#title-continue", Button).disabled is True

        _press(pilot, "#title-new")
        await pilot.pause()
        app.screen.query_one("#hero-name", Input).value = "Rovan"
        app.screen.query_one("#class-select", Select).value = CLASS_WITCHER
        _press(pilot, "#create-hero")
        await pilot.pause()

        assert app.screen.query_one("#open-character", Button) is not None
        profile = app.controllers.character.profile()
        assert profile is not None
        assert profile.character.name == "Rovan"
        assert profile.character.class_name == CLASS_WITCHER
        assert profile.character.gold == 100

        _press(pilot, "#open-character")
        await pilot.pause()
        assert "Rovan" in str(app.screen.query_one("#character-stats").content)
        _press(pilot, "#character-rest")
        await pilot.pause()
        await pilot.press("escape")
        await pilot.pause()

        _press(pilot, "#open-shop")
        await pilot.pause()
        table = app.screen.query_one("#shop-buy-table", DataTable)
        assert table.row_count == 21
        bow_id = next(item_id for item_id, item in app.screen.offers.items() if item.name == "Krótki łuk")
        app.screen.buy_item_id = bow_id
        app.screen._ask_buy()
        await pilot.pause()
        _press(pilot, "#confirm-yes")
        await pilot.pause()
        assert app.controllers.character.profile().character.gold == 65
        await pilot.press("escape")
        await pilot.pause()

        _press(pilot, "#open-inventory")
        await pilot.pause()
        assert app.screen.query_one("#inventory-table", DataTable).row_count == 2
        _press(pilot, "#inventory-equip")
        await pilot.pause()
        await pilot.press("escape")
        await pilot.pause()

        _press(pilot, "#open-quests")
        await pilot.pause()
        assert app.screen.query_one("#quest-table", DataTable).row_count == 5
        _press(pilot, "#quest-embark")
        await pilot.pause()
        _press(pilot, "#confirm-yes")
        await pilot.pause()
        assert app.screen.query_one("#outcome-text") is not None
        _press(pilot, "#outcome-close")
        await pilot.pause()
        await pilot.press("escape")
        await pilot.pause()

        _press(pilot, "#open-stats")
        await pilot.pause()
        assert "Wyprawy:" in str(app.screen.query_one("#stats-text").content)
        _press(pilot, "#stats-back")
        await pilot.pause()

        _press(pilot, "#open-help")
        await pilot.pause()
        assert "Ekwipunek" in str(app.screen.query_one("#help-text").content)
        _press(pilot, "#help-back")
        await pilot.pause()

        _press(pilot, "#open-history")
        await pilot.pause()
        assert app.screen.query_one("#history-exp", DataTable).row_count == 1
        assert app.screen.query_one("#history-tx", DataTable).row_count == 1
        assert "Sukcesy:" in str(app.screen.query_one("#history-stats").content)
        await pilot.press("escape")
        await pilot.pause()

        _press(pilot, "#save-back")
        await pilot.pause()
        assert app.screen.query_one("#title-continue", Button).disabled is False

    reopened = build_app(path, rng=SequenceRng([]))
    saved = reopened.controllers.character.profile()
    assert saved is not None
    assert saved.character.name == "Rovan"
    assert saved.character.gold == 95
    assert saved.character.experience == 25
    assert saved.weapon is not None
    assert saved.weapon.name == "Krótki łuk"
    assert saved.effective_agility == 12

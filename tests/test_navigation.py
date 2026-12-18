"""Strzałki przesuwają wybór. Tab nie jest potrzebny."""

import asyncio

from textual.widgets import Button, TabbedContent

from main import build_app
from models.character import CLASS_WITCHER


def _press(pilot, selector: str) -> None:
    pilot.app.screen.query_one(selector, Button).press()


def test_arrows_move_between_buttons_and_tab_stays_put(tmp_path) -> None:
    asyncio.run(_arrows(tmp_path))


def test_list_arrows_reach_buttons_filters_and_tabs(tmp_path) -> None:
    asyncio.run(_lists(tmp_path))


async def _arrows(tmp_path) -> None:
    app = build_app(tmp_path / "ui.db")
    async with app.run_test(size=(120, 42)) as pilot:
        await pilot.pause()
        new_game = app.screen.query_one("#title-new", Button)
        quit_game = app.screen.query_one("#title-quit", Button)
        assert new_game.has_focus

        await pilot.press("down")
        await pilot.pause()
        assert quit_game.has_focus

        await pilot.press("tab")
        await pilot.pause()
        assert quit_game.has_focus

        await pilot.press("up")
        await pilot.pause()
        assert new_game.has_focus

        await pilot.press("enter")
        await pilot.pause()
        await pilot.press("R", "o", "v", "a", "n")
        await pilot.press("escape")
        await pilot.pause()
        assert app.screen.query_one("#title-new", Button) is not None
        await pilot.press("enter")
        await pilot.pause()
        await pilot.press("R", "o", "v", "a", "n")
        await pilot.press("down")
        await pilot.pause()
        choice = app.screen.query_one("#class-select")
        assert choice.has_focus
        await pilot.press("right", "right", "right")
        await pilot.pause()
        assert choice.value == CLASS_WITCHER
        assert choice.expanded is False

        await pilot.press("down")
        await pilot.pause()
        assert app.screen.query_one("#create-hero", Button).has_focus
        await pilot.press("enter")
        await pilot.pause()
        assert app.screen.query_one("#open-character", Button).has_focus

        await pilot.press("escape")
        await pilot.pause()
        assert app.screen.query_one("#title-new", Button) is not None


async def _lists(tmp_path) -> None:
    app = build_app(tmp_path / "ui.db")
    async with app.run_test(size=(120, 42)) as pilot:
        await pilot.pause()
        _press(pilot, "#title-new")
        await pilot.pause()
        app.screen.query_one("#hero-name").value = "Rovan"
        app.screen.query_one("#class-select").value = CLASS_WITCHER
        _press(pilot, "#create-hero")
        await pilot.pause()

        _press(pilot, "#open-inventory")
        await pilot.pause()
        await pilot.press("down")
        await pilot.pause()
        assert app.screen.query_one("#inventory-details", Button).has_focus
        await pilot.press("up")
        await pilot.pause()
        assert app.screen.query_one("#inventory-table").has_focus
        await pilot.press("up")
        await pilot.pause()
        sort_by = app.screen.query_one("#inventory-sort")
        assert sort_by.has_focus
        await pilot.press("right")
        await pilot.pause()
        assert sort_by.value == "price"
        await pilot.press("escape")
        await pilot.pause()

        _press(pilot, "#open-shop")
        await pilot.pause()
        assert app.screen.query_one("#shop-tabs", TabbedContent).active == "shop-buy-tab"
        await pilot.press("right")
        await pilot.pause()
        assert app.screen.query_one("#shop-tabs", TabbedContent).active == "shop-sell-tab"
        assert app.screen.query_one("#shop-sell-table").has_focus

        _press(pilot, "#shop-sell")
        await pilot.pause()
        yes = app.screen.query_one("#confirm-yes", Button)
        no = app.screen.query_one("#confirm-no", Button)
        assert yes.has_focus
        await pilot.press("right")
        await pilot.pause()
        assert no.has_focus
        await pilot.press("left")
        await pilot.pause()
        assert yes.has_focus
        await pilot.press("tab")
        await pilot.pause()
        assert yes.has_focus

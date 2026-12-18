"""Ekran tytułowy, tworzenie postaci i menu główne."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Footer, Header, Input, Static

from views.components.navigation import Choice

from models.character import CLASS_PRESETS
from views.components.dialogs import ConfirmScreen
from views.components.game_screen import GameScreen
from views.components.status_panel import StatusPanel


class TitleScreen(GameScreen):
    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(id="title-wrap"):
            yield Static("†", classes="ornament")
            yield Static("LOOTMASTER", classes="banner")
            yield Static("Księga łowcy potworów", classes="banner-sub")
            yield Static(
                "Twoja stal jest gotowa. Niech noc nie zastanie cię bez broni.",
                classes="flavor",
            )
            yield Button("Kontynuuj", id="title-continue", variant="success")
            yield Button("Nowa postać", id="title-new", variant="primary")
            yield Button("Wyjście", id="title-quit", variant="error")
            yield Static("Strzałki wybierają. Enter zatwierdza. Escape wychodzi z gry.", classes="hint")
        yield Footer()

    def on_mount(self) -> None:
        self._refresh_continue()
        if self.query_one("#title-continue", Button).disabled:
            self.query_one("#title-new", Button).focus()
        else:
            self.query_one("#title-continue", Button).focus()

    def on_screen_resume(self) -> None:
        self._refresh_continue()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "title-continue":
            self.action_continue_game()
        elif event.button.id == "title-new":
            self.action_new_game()
        elif event.button.id == "title-quit":
            self.action_quit_game()

    def action_continue_game(self) -> None:
        if not self.app.controllers.character.has_character():
            self.notify("Nie ma jeszcze kogo prowadzić.", severity="warning", markup=False)
            return
        self.app.push_screen(GameMenuScreen())

    def action_new_game(self) -> None:
        if self.app.controllers.character.has_character():
            self.app.push_screen(
                ConfirmScreen(
                    "Nowa księga wymaże dotychczasową postać, jej ekwipunek i historię.",
                    title="Nowa postać",
                    danger=True,
                ),
                self._open_creator,
            )
            return
        self.app.push_screen(CreateCharacterScreen())

    def _open_creator(self, confirmed: bool | None) -> None:
        if confirmed:
            self.app.push_screen(CreateCharacterScreen())

    def action_quit_game(self) -> None:
        self.app.exit()

    def action_back(self) -> None:
        self.action_quit_game()

    def _refresh_continue(self) -> None:
        button = self.query_one("#title-continue", Button)
        button.disabled = not self.app.controllers.character.has_character()


class CreateCharacterScreen(GameScreen):
    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(id="create-wrap", classes="panel"):
            yield Static("Nowa postać", classes="section-title")
            yield Static("Imię łowcy", classes="label")
            yield Input(placeholder="Na przykład Rovan", id="hero-name", max_length=24)
            yield Static("Klasa", classes="label")
            yield Choice(
                [(preset.label, preset.code) for preset in CLASS_PRESETS.values()],
                prompt="Wybierz klasę",
                id="class-select",
                allow_blank=True,
            )
            yield Static("Wybierz klasę, żeby zobaczyć, jak walczy.", id="class-desc", markup=False)
            yield Button("Rozpocznij drogę", id="create-hero", variant="success")
            yield Button("Wróć", id="create-back")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#create-wrap").border_title = "Powołanie"
        self.query_one("#hero-name", Input).focus()

    def on_select_changed(self, event: Choice.Changed) -> None:
        if event.select.id != "class-select":
            return
        description = self.app.controllers.character.class_description(
            "" if event.value is Choice.BLANK else str(event.value)
        )
        self.query_one("#class-desc", Static).update(description)

    def on_input_submitted(self, event: Input.Submitted) -> None:
        if event.input.id == "hero-name":
            self._create()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "create-hero":
            self._create()
        elif event.button.id == "create-back":
            self.action_back()

    def _create(self) -> None:
        name = self.query_one("#hero-name", Input).value
        class_name = self.query_one("#class-select", Choice).value
        if class_name is Choice.BLANK:
            self.notify("Wybierz klasę.", severity="warning", markup=False)
            return
        result = self.app.controllers.character.create(str(name), str(class_name))
        self.tell(result)
        if result.ok:
            self.app.switch_screen(GameMenuScreen())


class GameMenuScreen(GameScreen):
    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Horizontal(id="menu-hub"):
            yield StatusPanel("menu", side=True)
            with Vertical(id="menu-wrap"):
                yield Static("Co czynisz, łowco?", classes="section-title")
                yield Button("Postać", id="open-character", variant="primary", compact=True)
                yield Button("Ekwipunek", id="open-inventory", variant="primary", compact=True)
                yield Button("Sklep", id="open-shop", variant="primary", compact=True)
                yield Button("Tablica zleceń", id="open-quests", variant="primary", compact=True)
                yield Button("Historia", id="open-history", variant="primary", compact=True)
                yield Button("Statystyki", id="open-stats", variant="primary", compact=True)
                yield Button("Pomoc", id="open-help", compact=True)
                yield Button("Zapis i powrót", id="save-back", compact=True)
                yield Button("Wyjście", id="quit-game", variant="error", compact=True)
                yield Static(
                    "Strzałki wybierają. Enter zatwierdza. Escape zapisuje i wraca.",
                    classes="hint",
                )
        yield Footer()

    def on_mount(self) -> None:
        self.refresh_status()
        self.query_one("#open-character", Button).focus()

    def on_screen_resume(self) -> None:
        self.refresh_status()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        actions = {
            "open-character": self.action_open_character,
            "open-inventory": self.action_open_inventory,
            "open-shop": self.action_open_shop,
            "open-quests": self.action_open_quests,
            "open-history": self.action_open_history,
            "open-stats": self.action_open_stats,
            "open-help": self.action_open_help,
            "save-back": self.action_save_back,
            "quit-game": self.action_quit_game,
        }
        action = actions.get(event.button.id or "")
        if action is not None:
            action()

    def action_open_character(self) -> None:
        from views.character_view import CharacterScreen

        self.app.push_screen(CharacterScreen())

    def action_open_inventory(self) -> None:
        from views.inventory_view import InventoryScreen

        self.app.push_screen(InventoryScreen())

    def action_open_shop(self) -> None:
        from views.shop_view import ShopScreen

        self.app.push_screen(ShopScreen())

    def action_open_quests(self) -> None:
        from views.quest_view import QuestScreen

        self.app.push_screen(QuestScreen())

    def action_open_history(self) -> None:
        from views.history_view import HistoryScreen

        self.app.push_screen(HistoryScreen())

    def action_open_stats(self) -> None:
        from views.stats_view import StatsScreen

        self.app.push_screen(StatsScreen())

    def action_open_help(self) -> None:
        from views.help_view import HelpScreen

        self.app.push_screen(HelpScreen())

    def action_save_back(self) -> None:
        result = self.app.controllers.character.save()
        self.notify(result.message, markup=False, timeout=4)
        self.app.pop_screen()

    def action_back(self) -> None:
        self.action_save_back()

    def action_quit_game(self) -> None:
        self.app.controllers.character.save()
        self.app.exit()

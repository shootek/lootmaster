"""Karta postaci i odpoczynek."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Button, Footer, Header, Static

from config import HP_PER_ENDURANCE_POINT, LEVEL_HP, POINTS_PER_LEVEL
from views.components.game_screen import GameScreen
from views.components.status_panel import StatusPanel
from views.formatting import profile_sheet


class CharacterScreen(GameScreen):
    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        yield StatusPanel("character")
        with Horizontal(id="character-body"):
            with Vertical(classes="panel", id="character-sheet"):
                yield Static("", id="character-stats", markup=False)
            with Vertical(classes="panel", id="character-notes"):
                yield Static("", id="character-story", markup=False)
                yield Button("Siła", id="spend-strength", variant="primary", compact=True)
                yield Button("Zręczność", id="spend-agility", variant="primary", compact=True)
                yield Button("Wytrzymałość", id="spend-endurance", variant="primary", compact=True)
                yield Button("Odpocznij przy ognisku", id="character-rest", variant="success")
                yield Button("Wróć", id="character-back")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#character-sheet").border_title = "Karta"
        self.query_one("#character-notes").border_title = "Droga"
        self.reload()
        self.query_one("#character-rest", Button).focus()

    def on_screen_resume(self) -> None:
        self.reload()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        spend = {
            "spend-strength": "strength",
            "spend-agility": "agility",
            "spend-endurance": "endurance",
        }
        if event.button.id in spend:
            result = self.app.controllers.character.spend(spend[event.button.id])
            self.tell(result)
            self.reload()
        elif event.button.id == "character-rest":
            result = self.app.controllers.character.rest()
            self.tell(result)
            self.reload()
        elif event.button.id == "character-back":
            self.action_back()

    def reload(self) -> None:
        self.refresh_status()
        profile = self.app.controllers.character.profile()
        if profile is None:
            self.query_one("#character-stats", Static).update("Brak postaci.")
            self.query_one("#character-story", Static).update("")
            return
        preset = profile.character
        story = "\n".join(
            [
                f"{preset.class_label} zaczyna od własnych statystyk. Dalszy wzrost wybierasz sam.",
                "",
                f"Każdy poziom daje {POINTS_PER_LEVEL} punkty rozwoju i +{LEVEL_HP} zdrowia.",
                "Punkt siły albo zręczności podnosi szansę wyprawy.",
                f"Punkt wytrzymałości daje +{HP_PER_ENDURANCE_POINT} zdrowia i mniejszą ranę po porażce.",
                "",
                "Próg następnego poziomu rośnie o 100 XP za każdy posiadany poziom.",
                "Poziom 2 kosztuje 100 XP, poziom 3 kolejne 200 XP, poziom 4 kolejne 300 XP.",
                "",
                "Ognisko przywraca połowę maksymalnego zdrowia.",
            ]
        )
        self.query_one("#character-stats", Static).update(profile_sheet(profile))
        self.query_one("#character-story", Static).update(story)

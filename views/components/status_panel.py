"""Pasek stanu postaci: zdrowie, doświadczenie, złoto i ekwipunek."""

from __future__ import annotations

from rich.text import Text
from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Static

from models.character import CharacterProfile
from views.formatting import bar, hp_style


class StatusPanel(Vertical):
    """Skrót postaci widoczny na ekranach gry.

    ``prefix`` rozróżnia kopie panelu, bo identyfikatory widgetów
    muszą być unikalne na całym stosie ekranów.
    """

    def __init__(self, prefix: str, *, side: bool = False, **kwargs) -> None:
        super().__init__(**kwargs)
        self.prefix = prefix
        if side:
            self.add_class("side")

    def compose(self) -> ComposeResult:
        prefix = self.prefix
        yield Static("", id=f"{prefix}-identity", markup=False)
        yield Static("", id=f"{prefix}-hp")
        yield Static("", id=f"{prefix}-xp")
        yield Static("", id=f"{prefix}-gold", markup=False)
        yield Static("", id=f"{prefix}-gear", markup=False)
        yield Static("", id=f"{prefix}-warning", markup=False)

    def show_profile(self, profile: CharacterProfile | None) -> None:
        identity = self.query_one(f"#{self.prefix}-identity", Static)
        hp_line = self.query_one(f"#{self.prefix}-hp", Static)
        xp_line = self.query_one(f"#{self.prefix}-xp", Static)
        gold_line = self.query_one(f"#{self.prefix}-gold", Static)
        gear_line = self.query_one(f"#{self.prefix}-gear", Static)
        warning = self.query_one(f"#{self.prefix}-warning", Static)

        if profile is None:
            identity.update("Księga jest pusta.")
            hp_line.update("")
            xp_line.update("")
            gold_line.update("")
            gear_line.update("")
            warning.update("")
            warning.display = False
            return

        character = profile.character
        identity.update(f"{character.name}   ·   {character.class_label}   ·   poziom {character.level}")

        hp = Text()
        hp.append("Zdrowie ", style="#a89888")
        hp.append(bar(character.current_health, character.max_health), style=hp_style(character.current_health, character.max_health))
        hp.append(f"  {character.current_health}/{character.max_health}")
        hp_line.update(hp)

        xp_goal = profile.xp_for_next or 1
        xp_current = profile.xp_into_level if profile.xp_for_next else xp_goal
        xp = Text()
        xp.append("Doświadczenie ", style="#a89888")
        xp.append(bar(xp_current, xp_goal), style="#c6a15a")
        if profile.xp_for_next == 0:
            xp.append("  maksymalny poziom")
        else:
            xp.append(f"  {profile.xp_into_level}/{profile.xp_for_next}")
        xp_line.update(xp)

        gold_line.update(f"Złoto: {character.gold}    Punkty: {character.unspent_points}")
        weapon = profile.weapon.name if profile.weapon else "brak"
        armor = profile.armor.name if profile.armor else "brak"
        helmet = profile.helmet.name if profile.helmet else "brak"
        accessory = profile.accessory.name if profile.accessory else "brak"
        gear_line.update(f"Broń: {weapon}   Zbroja: {armor}\nHełm: {helmet}   Akcesorium: {accessory}")

        if character.current_health <= 0:
            warning.display = True
            warning.update("Nie ustoisz na nogach. Odpocznij albo wypij miksturę.")
        else:
            warning.display = False
            warning.update("")

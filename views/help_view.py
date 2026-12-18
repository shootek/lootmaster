"""Skróty klawiszowe i krótki opis ekranów."""

from __future__ import annotations

from textual.app import ComposeResult
from textual.containers import Vertical
from textual.widgets import Button, Footer, Header, Static

from views.components.game_screen import GameScreen


HELP_TEXT = """
Nawigacja
  Góra i dół przesuwają wybór. Na końcu listy schodzą do przycisków.
  Lewo i prawo robią to samo między przyciskami.
  W filtrach lewo i prawo zmieniają wartość.
  W sklepie i historii lewo i prawo zmieniają zakładkę.
  W polu imienia lewo i prawo przesuwają kursor, góra i dół wychodzą z pola.
  Enter zatwierdza podświetlony przycisk.
  Escape wraca. W menu głównym przy okazji zapisuje grę.

Postać
  Przyciski siły, zręczności i wytrzymałości wydają punkt rozwoju.
  Odpoczynek przy ognisku leczy połowę maksymalnego zdrowia.

Ekwipunek
  Zaznacz przedmiot i zejdź do przycisku: szczegóły, wyposaż, zdejmij, mikstura.
  Jeden przedmiot na slot: broń, zbroja, hełm, akcesorium.

Sklep
  Kupno i sprzedaż pytają o potwierdzenie.
  W oknie potwierdzenia strzałki wybierają Tak albo Nie.
  Sprzedaż zwraca połowę ceny katalogowej.

Zlecenia
  Szansa zależy od siły, zręczności, wytrzymałości i trudności.
  Przy zerowym zdrowiu albo za niskim poziomie wyprawa się nie zacznie.
""".strip()


class HelpScreen(GameScreen):
    def compose(self) -> ComposeResult:
        yield Header(show_clock=False)
        with Vertical(classes="panel", id="help-sheet"):
            yield Static("Pomoc", classes="section-title")
            yield Static(HELP_TEXT, id="help-text", markup=False)
            yield Button("Wróć", id="help-back")
        yield Footer()

    def on_mount(self) -> None:
        self.query_one("#help-sheet").border_title = "Księga skrótów"
        self.query_one("#help-back", Button).focus()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        if event.button.id == "help-back":
            self.action_back()

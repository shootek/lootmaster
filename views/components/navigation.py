"""Nawigacja klawiaturą: strzałki, Enter i Escape.

Tabele i listy wyboru nie zatrzymują strzałek na sobie. Na końcu listy
fokus przechodzi do sąsiedniego przycisku, a lewo i prawo albo zmieniają
zakładkę, albo wartość filtra.
"""

from __future__ import annotations

from textual.binding import Binding
from textual import on
from textual.widgets import DataTable, Select, TabbedContent, TabPane
from textual.widgets._select import SelectCurrent


class Sheet(DataTable):
    """Tabela, z której da się wyjść strzałkami."""

    def action_cursor_up(self) -> None:
        if self.row_count <= 0 or self.cursor_row <= 0:
            self.app.action_focus_previous()
            return
        super().action_cursor_up()

    def action_cursor_down(self) -> None:
        if self.row_count <= 0 or self.cursor_row >= self.row_count - 1:
            self.app.action_focus_next()
            return
        super().action_cursor_down()

    def action_cursor_left(self) -> None:
        if not self._turn_page(-1):
            self.app.action_focus_previous()

    def action_cursor_right(self) -> None:
        if not self._turn_page(1):
            self.app.action_focus_next()

    def action_select_cursor(self) -> None:
        """Enter schodzi do przycisku pod listą."""
        self.app.action_focus_next()

    def _turn_page(self, direction: int) -> bool:
        """Przełącza zakładkę, gdy tabela leży w TabbedContent. Inaczej zwraca fałsz."""
        book = self._book()
        if book is None:
            return False
        panes = [pane for pane in book.query(TabPane) if pane.id]
        if len(panes) < 2:
            return False
        ids = [pane.id for pane in panes]
        try:
            index = ids.index(book.active)
        except ValueError:
            index = 0
        book.active = ids[(index + direction) % len(ids)]
        pane = book.active_pane
        if pane is None:
            return True
        tables = list(pane.query(Sheet))
        if tables:
            tables[0].focus()
        return True

    def _book(self) -> TabbedContent | None:
        node = self.parent
        while node is not None:
            if isinstance(node, TabbedContent):
                return node
            node = node.parent
        return None


class Choice(Select):
    """Lista bez wysuwanego menu. Lewo i prawo zmieniają wartość, góra i dół fokus."""

    BINDINGS = [
        Binding("left", "cycle(-1)", show=False),
        Binding("right", "cycle(1)", show=False),
        Binding("up", "app.focus_previous", show=False),
        Binding("down", "app.focus_next", show=False),
        Binding("enter", "app.focus_next", show=False),
        Binding("space", "cycle(1)", show=False),
    ]

    def __init__(self, *args, **kwargs) -> None:
        kwargs.setdefault("type_to_search", False)
        super().__init__(*args, **kwargs)

    @on(SelectCurrent.Toggle)
    def _keep_list_closed(self, event: SelectCurrent.Toggle) -> None:
        """Klik też tylko przełącza wartość, bez osobnego trybu listy."""
        event.stop()
        self.expanded = False
        self.action_cycle(1)

    def action_cycle(self, step: int) -> None:
        step = int(step)
        options = [value for _prompt, value in self._options if value is not self.BLANK]
        if not options:
            return
        if self.value not in options:
            self.value = options[0] if step > 0 else options[-1]
            return
        index = options.index(self.value)
        self.value = options[(index + step) % len(options)]

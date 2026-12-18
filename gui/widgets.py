"""Kontrolki rysowane samym Tk: przyciski, paski, liczniki, przełączniki i tabele.

Każda kontrolka ma metodę ustawiającą nową wartość, która nic nie robi,
gdy wartość się nie zmieniła. To podstawa odświeżania wyłącznie zmienionych
elementów — ekran może zawołać ``set`` z tymi samymi danymi bez kosztu.
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from tkinter import ttk

from gui import theme
from gui.anim import Animator, ease_in_out_cubic, ease_out_cubic, mix


def app_of(widget: tk.Misc):
    """Zwraca obiekt aplikacji (korzeń Tk) z animatorem i czcionkami — także z okien modalnych."""
    return widget._root()


# --------------------------------------------------------------------------- przycisk


class AnimatedButton(tk.Label):
    """Przycisk z płynnym podświetleniem. Mysz: klik. Klawiatura: Enter, spacja, strzałki."""

    def __init__(
        self,
        parent: tk.Misc,
        text: str,
        command: Callable[[], None] | None = None,
        *,
        variant: str = "default",
        width: int | None = None,
        small: bool = False,
        anchor: str = "center",
    ) -> None:
        self._base, self._hover, self._fg = theme.BUTTON_VARIANTS[variant]
        root = app_of(parent)
        super().__init__(
            parent,
            text=text,
            bg=self._base,
            fg=self._fg,
            font=root.fonts.small if small else root.fonts.button,
            padx=12 if small else 18,
            pady=4 if small else 8,
            cursor="hand2",
            takefocus=1,
            highlightthickness=2,
            highlightbackground=parent.cget("bg"),
            highlightcolor=theme.GOLD_BRIGHT,
            anchor=anchor,
        )
        if width:
            self.configure(width=width)
        self.command = command
        self._disabled = False
        self._hovered = False
        self._focused = False
        self._pressed = False
        self._level = 0.0  # 0 = spoczynek, 1 = podświetlony
        self.animator: Animator = root.animator

        self.bind("<Enter>", lambda _e: self._set_hover(True))
        self.bind("<Leave>", lambda _e: self._set_hover(False))
        self.bind("<FocusIn>", lambda _e: self._set_focus(True))
        self.bind("<FocusOut>", lambda _e: self._set_focus(False))
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        for key in ("<Return>", "<KP_Enter>", "<space>"):
            self.bind(key, lambda _e: (self.invoke(), "break")[1])
        bind_arrow_focus(self)

    # API zgodne z tk.Button
    def invoke(self) -> None:
        if self._disabled or self.command is None:
            return
        self._click_flash()
        self.command()

    @property
    def disabled(self) -> bool:
        return self._disabled

    def set_disabled(self, disabled: bool) -> None:
        if disabled == self._disabled:
            return
        self._disabled = disabled
        self.configure(
            takefocus=0 if disabled else 1,
            cursor="arrow" if disabled else "hand2",
            fg=theme.DIM if disabled else self._fg,
            bg=theme.SURFACE if disabled else self._base,
        )
        if disabled and self.focus_get() is self:
            self.tk_focusNext().focus_set()

    def set_text(self, text: str) -> None:
        if self.cget("text") != text:
            self.configure(text=text)

    # wewnętrzne
    def _set_hover(self, value: bool) -> None:
        self._hovered = value
        self._animate()

    def _set_focus(self, value: bool) -> None:
        self._focused = value
        self._animate()

    def _animate(self) -> None:
        if self._disabled:
            return
        target = 1.0 if (self._hovered or self._focused) else 0.0
        start = self._level

        def step(p: float) -> None:
            self._level = start + (target - start) * p
            self.configure(bg=mix(self._base, self._hover, self._level))

        self.animator.tween(("btn", str(self)), 140, step, owner=self)

    def _on_press(self, _event: tk.Event) -> None:
        if self._disabled:
            return
        self._pressed = True
        self.configure(bg=mix(self._hover, theme.GOLD, 0.35))

    def _on_release(self, event: tk.Event) -> None:
        if not self._pressed:
            return
        self._pressed = False
        inside = 0 <= event.x < self.winfo_width() and 0 <= event.y < self.winfo_height()
        self.configure(bg=mix(self._base, self._hover, self._level))
        if inside:
            self.focus_set()
            self.invoke()

    def _click_flash(self) -> None:
        flash = mix(self._hover, theme.GOLD_BRIGHT, 0.45)

        def step(p: float) -> None:
            base = mix(self._base, self._hover, self._level)
            self.configure(bg=mix(flash, base, p))

        self.animator.tween(("btn", str(self)), 260, step, owner=self)


def bind_arrow_focus(widget: tk.Misc, *, vertical: bool = True, horizontal: bool = True) -> None:
    """Strzałki przenoszą fokus, tak jak w wersji tekstowej."""

    def move(forward: bool) -> str:
        target = widget.tk_focusNext() if forward else widget.tk_focusPrev()
        if target is not None:
            target.focus_set()
        return "break"

    if vertical:
        widget.bind("<Up>", lambda _e: move(False))
        widget.bind("<Down>", lambda _e: move(True))
    if horizontal:
        widget.bind("<Left>", lambda _e: move(False))
        widget.bind("<Right>", lambda _e: move(True))


# --------------------------------------------------------------------------- panel z tytułem


class Panel(tk.Frame):
    """Ramka z tytułem w stylu „border_title” z wersji tekstowej."""

    def __init__(self, parent: tk.Misc, title: str = "", *, padding: int = 14) -> None:
        super().__init__(parent, bg=theme.SURFACE, highlightthickness=1, highlightbackground=theme.BORDER)
        root = app_of(parent)
        if title:
            head = tk.Frame(self, bg=theme.SURFACE)
            head.pack(fill="x", padx=padding, pady=(10, 0))
            tk.Label(head, text=title.upper(), bg=theme.SURFACE, fg=theme.GOLD, font=root.fonts.small).pack(
                side="left"
            )
            tk.Frame(head, bg=theme.BORDER, height=1).pack(side="left", fill="x", expand=True, padx=(10, 0))
        self.body = tk.Frame(self, bg=theme.SURFACE)
        self.body.pack(fill="both", expand=True, padx=padding, pady=(8, padding))


class WrapLabel(tk.Label):
    """Etykieta, która zawija tekst do szerokości rodzica i aktualizuje się tylko przy zmianie."""

    def __init__(self, parent: tk.Misc, text: str = "", **kwargs) -> None:
        kwargs.setdefault("bg", parent.cget("bg"))
        kwargs.setdefault("fg", theme.FG)
        kwargs.setdefault("justify", "left")
        kwargs.setdefault("anchor", "nw")
        super().__init__(parent, text=text, **kwargs)
        self.bind("<Configure>", self._rewrap)

    def _rewrap(self, event: tk.Event) -> None:
        width = max(80, event.width - 4)
        if int(self.cget("wraplength") or 0) != width:
            self.configure(wraplength=width)

    def set_text(self, text: str) -> bool:
        if self.cget("text") == text:
            return False
        self.configure(text=text)
        return True


def flash_widget(widget: tk.Misc, color: str, *, prop: str = "fg", duration: int = 900) -> None:
    """Krótki błysk koloru (np. zmieniona liczba), wraca do koloru bazowego widgetu."""
    base = getattr(widget, "_flash_base", None) or widget.cget(prop)
    widget._flash_base = base  # type: ignore[attr-defined]

    def step(p: float) -> None:
        widget.configure(**{prop: mix(color, base, p)})

    app_of(widget).animator.tween(("flash", str(widget), prop), duration, step, easing=ease_in_out_cubic, owner=widget)


# --------------------------------------------------------------------------- liczniki i paski


class CountLabel(tk.Label):
    """Liczba, która płynnie dolicza się do nowej wartości i błyska kolorem kierunku zmiany."""

    def __init__(self, parent: tk.Misc, fmt: Callable[[int], str] = str, **kwargs) -> None:
        kwargs.setdefault("bg", parent.cget("bg"))
        kwargs.setdefault("fg", theme.FG)
        super().__init__(parent, **kwargs)
        self.fmt = fmt
        self.value: int | None = None
        self._base_fg = kwargs["fg"]

    def set_value(self, value: int, *, animate: bool = True) -> None:
        if value == self.value:
            return
        old = self.value
        self.value = value
        if old is None or not animate:
            self.configure(text=self.fmt(value))
            return
        up = value > old
        color = theme.SUCCESS_BRIGHT if up else theme.BLOOD_BRIGHT
        base = self._base_fg

        def step(p: float) -> None:
            shown = round(old + (value - old) * p)
            self.configure(text=self.fmt(shown), fg=mix(color, base, max(0.0, p * 1.2 - 0.2)))

        app_of(self).animator.tween(("count", str(self)), 700, step, owner=self)


class AnimatedBar(tk.Canvas):
    """Pasek zdrowia/doświadczenia. Spadek zostawia „ślad rany”, który znika z opóźnieniem."""

    def __init__(self, parent: tk.Misc, *, height: int = 18, trail_color: str = "#d8b070") -> None:
        height = round(height * app_of(parent).scale)
        super().__init__(parent, height=height, bg=parent.cget("bg"), highlightthickness=0, bd=0)
        self.trail_color = trail_color
        self.ratio = 0.0
        self.trail = 0.0
        self.color = theme.GOLD
        self.text = ""
        self._target: tuple[int, int, str, str] | None = None
        self.track = self.create_rectangle(0, 0, 0, 0, fill=theme.BG, outline=theme.BORDER)
        self.trail_rect = self.create_rectangle(0, 0, 0, 0, fill=trail_color, width=0)
        self.fill_rect = self.create_rectangle(0, 0, 0, 0, fill=self.color, width=0)
        self.shine = self.create_rectangle(0, 0, 0, 0, fill="", width=0)
        root = app_of(parent)
        self.label = self.create_text(0, 0, text="", fill=theme.FG, font=root.fonts.small)
        self.bind("<Configure>", lambda _e: self._draw())

    def set(self, current: int, maximum: int, color: str, text: str, *, animate: bool = True) -> None:
        target = (current, maximum, color, text)
        if target == self._target:
            return
        self._target = target
        new_ratio = 0.0 if maximum <= 0 else max(0.0, min(1.0, current / maximum))
        old_ratio, old_color = self.ratio, self.color
        self.text = text
        animator = app_of(self).animator
        if not animate:
            self.ratio = self.trail = new_ratio
            self.color = color
            self._draw()
            return

        if new_ratio < old_ratio:
            # spadek: wypełnienie od razu maleje, ślad zostaje i dogania po chwili
            self.trail = max(self.trail, old_ratio)
            trail_start = self.trail

            def shrink(p: float) -> None:
                self.ratio = old_ratio + (new_ratio - old_ratio) * p
                self.color = mix(old_color, color, p)
                self._draw()

            def follow(p: float) -> None:
                self.trail = trail_start + (new_ratio - trail_start) * p
                self._draw()

            animator.tween(("bar", str(self)), 260, shrink, owner=self)
            self.after(450, lambda: animator.tween(("bar-trail", str(self)), 600, follow, owner=self))
        else:
            # wzrost: ślad wyprzedza, wypełnienie rośnie płynnie
            self.trail = new_ratio

            def grow(p: float) -> None:
                self.ratio = old_ratio + (new_ratio - old_ratio) * p
                self.color = mix(old_color, color, p)
                self._draw()

            animator.cancel(("bar-trail", str(self)))
            animator.tween(("bar", str(self)), 750, grow, easing=ease_in_out_cubic, owner=self)

    def _draw(self) -> None:
        w = max(2, self.winfo_width())
        h = max(2, self.winfo_height())
        inner = w - 2
        self.coords(self.track, 0, 0, w - 1, h - 1)
        self.coords(self.trail_rect, 1, 1, 1 + inner * self.trail, h - 1)
        self.coords(self.fill_rect, 1, 1, 1 + inner * self.ratio, h - 1)
        self.itemconfigure(self.fill_rect, fill=self.color)
        self.itemconfigure(self.trail_rect, fill=self.trail_color if self.trail > self.ratio else self.color)
        self.coords(self.label, w / 2, h / 2)
        self.itemconfigure(self.label, text=self.text)


# --------------------------------------------------------------------------- przełącznik segmentowy


class Segmented(tk.Frame):
    """Wybór jednej z kilku wartości. Mysz: klik. Klawiatura: lewo/prawo zmienia, góra/dół wychodzi."""

    def __init__(
        self,
        parent: tk.Misc,
        options: Sequence[tuple[str, str]],
        value: str | None = None,
        on_change: Callable[[str], None] | None = None,
        *,
        large: bool = False,
    ) -> None:
        super().__init__(
            parent,
            bg=theme.SURFACE,
            takefocus=1,
            highlightthickness=2,
            highlightbackground=parent.cget("bg"),
            highlightcolor=theme.GOLD_BRIGHT,
        )
        root = app_of(parent)
        self.options = list(options)
        self.on_change = on_change
        self.value = value
        self._labels: dict[str, tk.Label] = {}
        font = root.fonts.button if large else root.fonts.small
        for label, key in self.options:
            item = tk.Label(
                self,
                text=label,
                bg=theme.SURFACE,
                fg=theme.MUTED,
                font=font,
                padx=16 if large else 12,
                pady=8 if large else 5,
                cursor="hand2",
            )
            item.pack(side="left")
            item.bind("<Button-1>", lambda _e, k=key: (self.focus_set(), self.select(k)))
            item.bind("<Enter>", lambda _e, w=item, k=key: self._hover(w, k, True))
            item.bind("<Leave>", lambda _e, w=item, k=key: self._hover(w, k, False))
            self._labels[key] = item
        self.bind("<Left>", lambda _e: (self.cycle(-1), "break")[1])
        self.bind("<Right>", lambda _e: (self.cycle(1), "break")[1])
        self.bind("<space>", lambda _e: (self.cycle(1), "break")[1])
        bind_arrow_focus(self, horizontal=False)
        self._paint(animate=False)

    def select(self, key: str, *, notify: bool = True) -> None:
        if key == self.value:
            return
        self.value = key
        self._paint()
        if notify and self.on_change:
            self.on_change(key)

    def cycle(self, step: int) -> None:
        keys = [k for _l, k in self.options]
        if self.value not in keys:
            self.select(keys[0] if step > 0 else keys[-1])
            return
        self.select(keys[(keys.index(self.value) + step) % len(keys)])

    def _hover(self, widget: tk.Label, key: str, inside: bool) -> None:
        if key != self.value:
            widget.configure(fg=theme.FG if inside else theme.MUTED, bg=theme.BOOST if inside else theme.SURFACE)

    def _paint(self, *, animate: bool = True) -> None:
        animator = app_of(self).animator
        for key, widget in self._labels.items():
            selected = key == self.value
            target_bg = theme.BLOOD if selected else theme.SURFACE
            target_fg = "#f3e6d4" if selected else theme.MUTED
            start_bg, start_fg = widget.cget("bg"), widget.cget("fg")

            def step(p: float, w=widget, sb=start_bg, tb=target_bg, sf=start_fg, tf=target_fg) -> None:
                w.configure(bg=mix(sb, tb, p), fg=mix(sf, tf, p))

            animator.tween(("seg", str(widget)), 200 if animate else 0, step, owner=widget)


# --------------------------------------------------------------------------- tabela z odświeżaniem różnicowym


@dataclass(frozen=True)
class Row:
    key: str
    values: tuple[str, ...]
    tag: str | None = None  # np. rzadkość — kolor tekstu


@dataclass(frozen=True)
class Column:
    id: str
    heading: str
    width: int = 100
    anchor: str = "w"
    stretch: bool = False


class Table(tk.Frame):
    """Treeview, który przy ``set_rows`` zmienia tylko te wiersze, które się różnią.

    Nowe i zmienione wiersze dostają krótki złoty błysk. Zaznaczenie jest
    zachowywane po kluczu, więc lista nie „skacze” po odświeżeniu.
    """

    def __init__(
        self,
        parent: tk.Misc,
        columns: Sequence[Column],
        *,
        on_select: Callable[[str | None], None] | None = None,
        on_activate: Callable[[str], None] | None = None,
        tag_colors: dict[str, str] | None = None,
        height: int = 10,
    ) -> None:
        super().__init__(parent, bg=theme.SURFACE, highlightthickness=1, highlightbackground=theme.BORDER)
        self.tree = ttk.Treeview(
            self,
            columns=[c.id for c in columns],
            show="headings",
            selectmode="browse",
            height=height,
        )
        scale = app_of(parent).scale
        for column in columns:
            self.tree.heading(column.id, text=column.heading, anchor=column.anchor)
            self.tree.column(column.id, width=round(column.width * scale), minwidth=40, anchor=column.anchor, stretch=column.stretch)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        scroll.pack(side="right", fill="y")

        self.tree.tag_configure("even", background=theme.SURFACE)
        self.tree.tag_configure("odd", background="#221719")
        for tag, color in (tag_colors or {}).items():
            self.tree.tag_configure(tag, foreground=color)

        self.on_select = on_select
        self.on_activate = on_activate
        self._rows: dict[str, Row] = {}
        self._order: list[str] = []
        self._flash_seq = 0
        self.tree.bind("<<TreeviewSelect>>", self._selected)
        self.tree.bind("<Double-1>", self._double)
        self.tree.bind("<Return>", self._enter)
        self.tree.bind("<KP_Enter>", self._enter)
        self.tree.bind("<FocusIn>", self._focus_in)
        # Jak w wersji tekstowej: na krańcu listy strzałka przenosi fokus dalej.
        self.tree.bind("<Up>", self._edge_up)
        self.tree.bind("<Down>", self._edge_down)

    def _edge_up(self, _event: tk.Event) -> str | None:
        if not self._order or self.tree.focus() in ("", self._order[0]):
            target = self.tree.tk_focusPrev()
            if target is not None:
                target.focus_set()
            return "break"
        return None

    def _edge_down(self, _event: tk.Event) -> str | None:
        if not self._order or self.tree.focus() in ("", self._order[-1]):
            target = self.tree.tk_focusNext()
            if target is not None:
                target.focus_set()
            return "break"
        return None

    # dane
    def set_rows(self, rows: Sequence[Row], *, flash: bool = True) -> None:
        tree = self.tree
        new_keys = [row.key for row in rows]
        new_set = set(new_keys)
        selected = self.selected_key
        had_rows = bool(self._rows)

        for key in [k for k in self._order if k not in new_set]:
            tree.delete(key)
            self._rows.pop(key, None)

        changed: list[str] = []
        for index, row in enumerate(rows):
            old = self._rows.get(row.key)
            if old is None:
                tree.insert("", index, iid=row.key, values=row.values, tags=self._tags(row, index))
                changed.append(row.key)
            else:
                if old.values != row.values:
                    tree.item(row.key, values=row.values)
                    changed.append(row.key)
                if old.tag != row.tag or (self._order.index(row.key) % 2) != (index % 2):
                    tree.item(row.key, tags=self._tags(row, index))
                if tree.index(row.key) != index:
                    tree.move(row.key, "", index)
            self._rows[row.key] = row
        self._order = new_keys

        if selected in new_set:
            if tree.selection() != (selected,):
                tree.selection_set(selected)
        elif new_keys:
            tree.selection_set(new_keys[0])
            tree.focus(new_keys[0])
        else:
            self._selected(None)
        if flash and had_rows:
            for key in changed:
                self._flash(key)

    def _tags(self, row: Row, index: int) -> tuple[str, ...]:
        zebra = "odd" if index % 2 else "even"
        return (row.tag, zebra) if row.tag else (zebra,)

    def _flash(self, key: str) -> None:
        self._flash_seq += 1
        tag = f"flash{self._flash_seq}"
        row = self._rows.get(key)
        if row is None:
            return
        index = self._order.index(key)
        base = "#221719" if index % 2 else theme.SURFACE
        self.tree.item(key, tags=((row.tag,) if row.tag else ()) + (tag,))
        self.tree.tag_configure(tag, background="#6b5530")

        def step(p: float) -> None:
            self.tree.tag_configure(tag, background=mix("#6b5530", base, p))

        def done() -> None:
            if self.tree.exists(key) and key in self._rows:
                self.tree.item(key, tags=self._tags(self._rows[key], self._order.index(key)))

        app_of(self).animator.tween(("row", str(self), tag), 900, step, on_done=done, owner=self)

    # zaznaczenie
    @property
    def selected_key(self) -> str | None:
        selection = self.tree.selection()
        return selection[0] if selection else None

    def select(self, key: str) -> None:
        if self.tree.exists(key):
            self.tree.selection_set(key)
            self.tree.focus(key)
            self.tree.see(key)

    def focus_table(self) -> None:
        self.tree.focus_set()
        key = self.selected_key or (self._order[0] if self._order else None)
        if key:
            self.tree.focus(key)
            self.tree.see(key)

    def _focus_in(self, _event: tk.Event) -> None:
        if not self.tree.focus() and self._order:
            key = self.selected_key or self._order[0]
            self.tree.focus(key)

    def _selected(self, _event: tk.Event | None) -> None:
        if self.on_select:
            self.on_select(self.selected_key)

    def _double(self, event: tk.Event) -> None:
        key = self.tree.identify_row(event.y)
        if key and self.on_activate:
            self.on_activate(key)

    def _enter(self, _event: tk.Event) -> str:
        key = self.selected_key
        if key and self.on_activate:
            self.on_activate(key)
        return "break"

    def __len__(self) -> int:
        return len(self._order)


def rarity_tags() -> dict[str, str]:
    return {rarity.value: color for rarity, color in theme.RARITY_COLORS.items()}


def shake(widget: tk.Misc) -> None:
    """Krótkie potrząśnięcie widgetu umieszczonego przez ``place`` — sygnał błędu."""
    info = widget.place_info()
    if not info:
        return
    base_x = int(float(info.get("x", 0) or 0))

    def step(p: float) -> None:
        import math

        offset = round(math.sin(p * math.pi * 6) * 10 * (1 - p))
        widget.place_configure(x=base_x + offset)

    app_of(widget).animator.tween(("shake", str(widget)), 380, step, easing=lambda t: t, owner=widget)


__all__ = [
    "AnimatedBar",
    "AnimatedButton",
    "Column",
    "CountLabel",
    "Panel",
    "Row",
    "Segmented",
    "Table",
    "WrapLabel",
    "bind_arrow_focus",
    "ease_out_cubic",
    "flash_widget",
    "rarity_tags",
    "shake",
]

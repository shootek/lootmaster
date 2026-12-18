"""Lekki silnik animacji oparty na ``after`` Tk.

Każda animacja ma klucz. Nowa animacja z tym samym kluczem przerywa
poprzednią, więc szybkie kliknięcia nie nakładają się na siebie.
Wszystkie animacje dzielą jeden zegar (~60 klatek na sekundę).
"""

from __future__ import annotations

import math
import time
import tkinter as tk
from collections.abc import Callable
from dataclasses import dataclass, field

FRAME_MS = 16


def linear(t: float) -> float:
    return t


def ease_out_cubic(t: float) -> float:
    return 1 - (1 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    return 4 * t * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 3 / 2


def ease_out_back(t: float) -> float:
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def ease_in_cubic(t: float) -> float:
    return t * t * t


def hex_to_rgb(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")
    return int(color[0:2], 16), int(color[2:4], 16), int(color[4:6], 16)


def rgb_to_hex(rgb: tuple[float, float, float]) -> str:
    return "#%02x%02x%02x" % tuple(max(0, min(255, round(v))) for v in rgb)


def mix(a: str, b: str, t: float) -> str:
    ra, ga, ba = hex_to_rgb(a)
    rb, gb, bb = hex_to_rgb(b)
    return rgb_to_hex((ra + (rb - ra) * t, ga + (gb - ga) * t, ba + (bb - ba) * t))


@dataclass
class _Tween:
    start: float
    duration: float
    step: Callable[[float], None]
    easing: Callable[[float], float]
    on_done: Callable[[], None] | None
    owner: tk.Misc | None = None
    loop: bool = False
    extra: dict = field(default_factory=dict)


class Animator:
    """Wspólny zegar wszystkich animacji okna."""

    def __init__(self, root: tk.Misc) -> None:
        self.root = root
        self._tweens: dict[object, _Tween] = {}
        self._job: str | None = None
        self.enabled = True

    def tween(
        self,
        key: object,
        duration_ms: int,
        step: Callable[[float], None],
        *,
        easing: Callable[[float], float] = ease_out_cubic,
        on_done: Callable[[], None] | None = None,
        owner: tk.Misc | None = None,
    ) -> None:
        """Woła ``step(p)`` z p od 0 do 1 przez ``duration_ms``.

        ``owner`` — widget, po którego zniszczeniu animacja cicho znika.
        """
        if not self.enabled or duration_ms <= 0:
            self._tweens.pop(key, None)
            step(1.0)
            if on_done:
                on_done()
            return
        self._tweens[key] = _Tween(time.perf_counter(), duration_ms / 1000, step, easing, on_done, owner)
        step(easing(0.0))
        self._schedule()

    def loop(self, key: object, period_ms: int, step: Callable[[float], None], owner: tk.Misc) -> None:
        """Animacja cykliczna: ``step`` dostaje fazę 0..1 bez końca (np. pulsowanie)."""
        if not self.enabled:
            return
        self._tweens[key] = _Tween(time.perf_counter(), period_ms / 1000, step, linear, None, owner, loop=True)
        self._schedule()

    def stop(self) -> None:
        """Zatrzymuje zegar (przy zamykaniu okna)."""
        self._tweens.clear()
        if self._job is not None:
            try:
                self.root.after_cancel(self._job)
            except tk.TclError:
                pass
            self._job = None

    def cancel(self, key: object) -> None:
        self._tweens.pop(key, None)

    def running(self, key: object) -> bool:
        return key in self._tweens

    def _schedule(self) -> None:
        if self._job is None and self._tweens:
            self._job = self.root.after(FRAME_MS, self._tick)

    def _tick(self) -> None:
        self._job = None
        now = time.perf_counter()
        finished: list[tuple[object, _Tween]] = []
        for key, tween in list(self._tweens.items()):
            if tween.owner is not None and not _alive(tween.owner):
                self._tweens.pop(key, None)
                continue
            elapsed = now - tween.start
            if tween.loop:
                phase = (elapsed / tween.duration) % 1.0
                _safe(tween.step, phase)
                continue
            progress = min(1.0, elapsed / tween.duration)
            _safe(tween.step, tween.easing(progress))
            if progress >= 1.0:
                finished.append((key, tween))
        for key, tween in finished:
            if self._tweens.get(key) is tween:
                del self._tweens[key]
            if tween.on_done:
                _safe(lambda _p: tween.on_done(), 1.0)
        self._schedule()


def pulse(phase: float) -> float:
    """Gładkie 0→1→0 dla fazy 0..1."""
    return (1 - math.cos(phase * 2 * math.pi)) / 2


def _alive(widget: tk.Misc) -> bool:
    try:
        return bool(widget.winfo_exists())
    except tk.TclError:
        return False


def _safe(fn: Callable[[float], None], value: float) -> None:
    try:
        fn(value)
    except tk.TclError:
        # Widget zniknął w trakcie klatki. Animacja nie może wywrócić aplikacji.
        pass

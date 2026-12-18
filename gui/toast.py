"""Powiadomienia wsuwane w prawym dolnym rogu (odpowiednik ``notify`` z Textual)."""

from __future__ import annotations

import tkinter as tk

from gui import theme
from gui.anim import ease_in_cubic, ease_out_back
from gui.widgets import app_of

SEVERITY = {
    "information": (theme.SUCCESS, "✓"),
    "warning": (theme.GOLD, "!"),
    "error": (theme.BLOOD_BRIGHT, "✕"),
}

WIDTH = 380
GAP = 10
MARGIN = 18


class ToastManager:
    def __init__(self, root: tk.Misc) -> None:
        self.root = root
        self.toasts: list[tk.Frame] = []

    def show(self, message: str, severity: str = "information", timeout_ms: int = 4500) -> None:
        root = app_of(self.root)
        color, icon = SEVERITY.get(severity, SEVERITY["information"])
        toast = tk.Frame(self.root, bg=theme.PANEL, highlightthickness=1, highlightbackground=color, cursor="hand2")
        tk.Frame(toast, bg=color, width=5).pack(side="left", fill="y")
        tk.Label(toast, text=icon, bg=theme.PANEL, fg=color, font=root.fonts.section, padx=10).pack(side="left")
        text = tk.Label(
            toast,
            text=message,
            bg=theme.PANEL,
            fg=theme.FG,
            font=root.fonts.body,
            wraplength=WIDTH - 70,
            justify="left",
            anchor="w",
            pady=10,
        )
        text.pack(side="left", fill="both", expand=True, padx=(0, 12))
        for widget in (toast, *toast.winfo_children()):
            widget.bind("<Button-1>", lambda _e, t=toast: self._dismiss(t))

        toast.place(relx=1.0, rely=1.0, x=WIDTH, y=-MARGIN, anchor="se", width=WIDTH)
        toast.update_idletasks()
        toast._y = -MARGIN  # type: ignore[attr-defined]
        self.toasts.append(toast)
        if len(self.toasts) > 4:
            self._dismiss(self.toasts[0])
        self._restack()

        def slide_in(p: float) -> None:
            toast.place_configure(x=round((1 - p) * (WIDTH + MARGIN)) - MARGIN)

        root.animator.tween(("toast-x", str(toast)), 420, slide_in, easing=ease_out_back, owner=toast)
        toast.after(timeout_ms, lambda: self._dismiss(toast))

    def _restack(self) -> None:
        animator = app_of(self.root).animator
        y = -MARGIN
        for toast in reversed(self.toasts):
            target = y
            start = getattr(toast, "_y", target)
            toast._y = target  # type: ignore[attr-defined]

            def step(p: float, t=toast, s=start, e=target) -> None:
                t.place_configure(y=round(s + (e - s) * p))

            animator.tween(("toast-y", str(toast)), 260, step, owner=toast)
            y -= toast.winfo_reqheight() + GAP

    def _dismiss(self, toast: tk.Frame) -> None:
        if toast not in self.toasts:
            return
        self.toasts.remove(toast)
        self._restack()
        animator = app_of(self.root).animator

        def slide_out(p: float) -> None:
            toast.place_configure(x=round(p * (WIDTH + MARGIN)) - MARGIN)

        animator.tween(("toast-x", str(toast)), 300, slide_out, easing=ease_in_cubic, on_done=toast.destroy, owner=toast)

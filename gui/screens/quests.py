"""Tablica zleceń i wyprawa."""

from __future__ import annotations

import tkinter as tk

from gui import theme
from gui.dialogs import ConfirmDialog, OutcomeDialog
from gui.screens.base import Screen
from gui.widgets import AnimatedBar, AnimatedButton, Column, Panel, Row, Table, WrapLabel
from models.expedition_result import ExpeditionResult
from models.quest import Quest


def chance_color(chance: int) -> str:
    if chance >= 70:
        return theme.SUCCESS
    if chance >= 40:
        return theme.GOLD
    return theme.BLOOD_BRIGHT


class QuestScreen(Screen):
    title = "Tablica zleceń"
    hints = [("Enter", "Podejmij wyprawę"), ("O", "Odpocznij"), ("Esc", "Wróć")]

    def __init__(self, app) -> None:
        super().__init__(app)
        self.quests: dict[str, Quest] = {}
        self.columnconfigure(0, weight=3)
        self.columnconfigure(1, weight=2, minsize=360)
        self.rowconfigure(0, weight=1)

        self.table = Table(
            self,
            [
                Column("name", "Zlecenie", 240, stretch=True),
                Column("difficulty", "Trudność", 100, anchor="center"),
                Column("level", "Poziom", 80, anchor="center"),
                Column("gold", "Złoto", 80, anchor="e"),
                Column("xp", "XP", 70, anchor="e"),
            ],
            on_select=lambda _k: self._show_selected(),
            on_activate=lambda _k: self.embark(),
            tag_colors={"locked": theme.DIM, "open": theme.FG},
        )
        self.table.grid(row=0, column=0, sticky="nsew", padx=(0, 14))

        card = Panel(self, "Zlecenie")
        card.grid(row=0, column=1, sticky="nsew")
        bg = theme.SURFACE
        self.q_name = tk.Label(card.body, text="", bg=bg, fg=theme.GOLD_BRIGHT, font=self.fonts.section, anchor="w")
        self.q_name.pack(fill="x")
        self.q_desc = WrapLabel(card.body, "", bg=bg, fg=theme.FG, font=self.fonts.body)
        self.q_desc.pack(fill="x", pady=(6, 10))
        facts = tk.Frame(card.body, bg=bg)
        facts.pack(fill="x")
        self.facts: dict[str, tk.Label] = {}
        for row, (key, label) in enumerate(
            (("difficulty", "Trudność"), ("level", "Wymagany poziom"), ("reward", "Nagroda"))
        ):
            tk.Label(facts, text=label, bg=bg, fg=theme.MUTED, font=self.fonts.body).grid(row=row, column=0, sticky="w")
            value = tk.Label(facts, text="", bg=bg, fg=theme.FG, font=self.fonts.bold)
            value.grid(row=row, column=1, sticky="w", padx=(16, 0), pady=2)
            self.facts[key] = value
        tk.Label(card.body, text="Szansa powodzenia", bg=bg, fg=theme.MUTED, font=self.fonts.small).pack(
            anchor="w", pady=(14, 2)
        )
        self.chance = AnimatedBar(card.body, height=26)
        self.chance.pack(fill="x")
        self.reason = WrapLabel(card.body, "", bg=bg, fg=theme.FG, font=self.fonts.body)
        self.reason.pack(fill="x", pady=(10, 0))

        actions = tk.Frame(card.body, bg=bg)
        actions.pack(side="bottom", fill="x")
        self.embark_btn = AnimatedButton(actions, "Podejmij wyprawę", self.embark, variant="error")
        self.embark_btn.pack(fill="x", pady=2)
        AnimatedButton(actions, "Odpocznij", self.rest, variant="success").pack(fill="x", pady=2)
        AnimatedButton(actions, "Wróć", self.back).pack(fill="x", pady=2)
        self.shortcuts["o"] = self.rest

    def initial_focus(self):
        return self.table

    def reload(self) -> None:
        level = self.store.snapshot.level
        quests = [q for q in self.controllers.expedition.quests() if q.id is not None]
        self.quests = {str(q.id): q for q in quests}
        self.table.set_rows(
            [
                Row(
                    str(q.id),
                    (
                        q.name if q.required_level <= level else f"🔒 {q.name}",
                        "◆" * q.difficulty,
                        str(q.required_level),
                        str(q.gold_reward),
                        str(q.xp_reward),
                    ),
                    "open" if q.required_level <= level else "locked",
                )
                for q in quests
            ]
        )
        self._show_selected()

    def _show_selected(self) -> None:
        key = self.table.selected_key
        quest = self.quests.get(key or "")
        character_id = self.store.character_id()
        if quest is None or quest.id is None or character_id is None:
            self.q_name.configure(text="Wybierz zlecenie z tablicy.")
            return
        preview = self.controllers.expedition.preview(character_id, quest.id)
        quest = preview.quest
        self.q_name.configure(text=quest.name)
        self.q_desc.set_text(quest.description)
        self.facts["difficulty"].configure(text=f"{'◆' * quest.difficulty}  ({quest.difficulty})")
        self.facts["level"].configure(text=str(quest.required_level))
        self.facts["reward"].configure(text=f"{quest.gold_reward} złota, {quest.xp_reward} XP")
        if preview.chance is None:
            self.chance.set(0, 100, theme.DIM, "—")
        else:
            self.chance.set(preview.chance, 100, chance_color(preview.chance), f"{preview.chance}%")
        self.reason.set_text(preview.blocked_reason or "Możesz wyruszyć.")
        self.reason.configure(fg=theme.BLOOD_BRIGHT if preview.blocked_reason else theme.SUCCESS_BRIGHT)

    def embark(self) -> None:
        quest = self.quests.get(self.table.selected_key or "")
        if quest is None or quest.id is None:
            self.warn("Wybierz zlecenie.")
            return
        character_id = self.character_id()
        if character_id is None:
            return
        preview = self.controllers.expedition.preview(character_id, quest.id)
        if preview.blocked_reason:
            self.app.toast(preview.blocked_reason, "error")
            return
        quest_id = quest.id
        ConfirmDialog(
            self.app,
            f"Ruszyć na zlecenie „{preview.quest.name}”?\nSzansa powodzenia: {preview.chance}%.",
            lambda ok: ok and self._embark(character_id, quest_id),
            title="Wyprawa",
            danger=True,
        )

    def _embark(self, character_id: int, quest_id: int) -> None:
        result = self.controllers.expedition.embark(character_id, quest_id)
        if not result.ok or not isinstance(result.payload, ExpeditionResult):
            self.act(result)
            return

        # Pasek stanu zmienia się dopiero po zamknięciu okna, żeby animacja
        # zdrowia, złota i doświadczenia była widoczna razem z wynikiem.
        def after_close() -> None:
            self.store.refresh()
            self.reload()

        OutcomeDialog(self.app, result.payload, result.message, after_close)

    def rest(self) -> None:
        self.act(self.controllers.character.rest())

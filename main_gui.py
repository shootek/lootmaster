"""Punkt startowy graficznej wersji LootMaster.

Uruchomienie: ``python main_gui.py`` z katalogu projektu.

Warstwy modelu, usług, repozytoriów i kontrolerów są te same co w wersji
tekstowej (``main.py``). Zmienia się tylko widok: ``gui`` zamiast ``views``.
"""

from __future__ import annotations

import random
from pathlib import Path

from bootstrap import build_context, setup_logging
from gui.app import GuiApp


def build_gui(db_path: Path | None = None, rng: random.Random | None = None, *, animations: bool = True) -> GuiApp:
    context = build_context(db_path, rng)
    return GuiApp(context.controllers, animations=animations)


def main() -> None:
    setup_logging()
    build_gui().mainloop()


if __name__ == "__main__":
    main()

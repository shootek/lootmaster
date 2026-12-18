"""Punkt startowy LootMaster.

Uruchomienie: ``python main.py`` z katalogu projektu.
Składanie warstw jest w ``bootstrap.py``, interfejs w ``views``.
"""

from __future__ import annotations

import random
from pathlib import Path

from bootstrap import build_context, setup_logging
from views.app import LootMasterApp


def build_app(db_path: Path | None = None, rng: random.Random | None = None) -> LootMasterApp:
    context = build_context(db_path, rng)
    return LootMasterApp(context.controllers)


def main() -> None:
    setup_logging()
    build_app().run()


if __name__ == "__main__":
    main()

"""Dopina starszą bazę do aktualnego schematu, nie kasując postaci."""

from __future__ import annotations

import sqlite3


def migrate(connection: sqlite3.Connection) -> None:
    """Uzupełnia kolumny i ograniczenia, których nie da się dodać przez CREATE IF NOT EXISTS.

    ``PRAGMA foreign_keys`` wolno zmienić tylko poza transakcją. ``executescript``
    kończy się commitem, więc w tym miejscu transakcja nie jest otwarta.
    """
    connection.execute("PRAGMA foreign_keys = OFF")
    _add_character_columns(connection)
    _rebuild_items_catalog(connection)
    connection.execute("PRAGMA foreign_keys = ON")


def _column_names(connection: sqlite3.Connection, table: str) -> set[str]:
    rows = connection.execute(f"PRAGMA table_info({table})").fetchall()
    return {row["name"] for row in rows}


def _add_character_columns(connection: sqlite3.Connection) -> None:
    if "characters" not in _tables(connection):
        return
    columns = _column_names(connection, "characters")
    if "unspent_points" not in columns:
        connection.execute(
            """
            ALTER TABLE characters
            ADD COLUMN unspent_points INTEGER NOT NULL DEFAULT 0
            CHECK (unspent_points >= 0)
            """
        )
    if "equipped_helmet_id" not in columns:
        connection.execute(
            """
            ALTER TABLE characters
            ADD COLUMN equipped_helmet_id INTEGER REFERENCES items(id) ON DELETE SET NULL
            """
        )
    if "equipped_accessory_id" not in columns:
        connection.execute(
            """
            ALTER TABLE characters
            ADD COLUMN equipped_accessory_id INTEGER REFERENCES items(id) ON DELETE SET NULL
            """
        )


def _rebuild_items_catalog(connection: sqlite3.Connection) -> None:
    """Odtwarza tabelę przedmiotów, gdy CHECK nie zna hełmów ani rzadkości „niezwykły”.

    Identyfikatory zostają te same, więc ekwipunek i historia nadal wskazują właściwe wiersze.
    """
    row = connection.execute(
        "SELECT sql FROM sqlite_master WHERE type = 'table' AND name = 'items'"
    ).fetchone()
    if row is None or row["sql"] is None:
        return
    definition = row["sql"]
    if "HELM" in definition and "NIEZWYKLY" in definition:
        return

    connection.execute(
        """
        CREATE TABLE items_v2 (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL UNIQUE,
            description TEXT NOT NULL,
            category TEXT NOT NULL CHECK (category IN ('BRON', 'ZBROJA', 'HELM', 'AKCESORIUM', 'MIKSTURA', 'MATERIAL')),
            rarity TEXT NOT NULL CHECK (rarity IN ('ZWYKLY', 'NIEZWYKLY', 'RZADKI', 'EPICKI', 'LEGENDARNY')),
            price INTEGER NOT NULL CHECK (price >= 0),
            strength_bonus INTEGER NOT NULL DEFAULT 0,
            agility_bonus INTEGER NOT NULL DEFAULT 0,
            endurance_bonus INTEGER NOT NULL DEFAULT 0,
            heal_value INTEGER NOT NULL DEFAULT 0 CHECK (heal_value >= 0),
            in_shop INTEGER NOT NULL DEFAULT 1 CHECK (in_shop IN (0, 1))
        )
        """,
    )
    connection.execute(
        """
        INSERT INTO items_v2 (
            id, name, description, category, rarity, price,
            strength_bonus, agility_bonus, endurance_bonus, heal_value, in_shop
        )
        SELECT
            id, name, description, category, rarity, price,
            strength_bonus, agility_bonus, endurance_bonus, heal_value, in_shop
        FROM items
        """,
    )
    connection.execute("DROP TABLE items")
    connection.execute("ALTER TABLE items_v2 RENAME TO items")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_items_category ON items(category)")
    connection.execute("CREATE INDEX IF NOT EXISTS idx_items_shop ON items(in_shop)")


def _tables(connection: sqlite3.Connection) -> set[str]:
    rows = connection.execute("SELECT name FROM sqlite_master WHERE type = 'table'").fetchall()
    return {row["name"] for row in rows}

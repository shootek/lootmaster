"""Połączenie z SQLite, inicjalizacja schematu i transakcje."""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

logger = logging.getLogger("lootmaster.database")


class Database:
    """Lokalna baza gry. Każda operacja dostaje własne połączenie.

    Klucze obce są włączane przy każdym połączeniu, bo SQLite
    nie pamięta tej flagi w pliku bazy.
    """

    def __init__(self, path: Path) -> None:
        self.path = Path(path)

    def connect(self) -> sqlite3.Connection:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def initialize(self) -> None:
        schema_path = Path(__file__).with_name("schema.sql")
        script = schema_path.read_text(encoding="utf-8")
        connection = self.connect()
        try:
            connection.executescript(script)
            from database.migrate import migrate

            migrate(connection)
            connection.commit()
        except sqlite3.Error:
            logger.exception("Nie udało się utworzyć schematu bazy")
            connection.rollback()
            raise
        finally:
            connection.close()

    @contextmanager
    def session(self) -> Iterator[sqlite3.Connection]:
        """Połączenie do odczytu. Nie zatwierdza zmian."""
        connection = self.connect()
        try:
            yield connection
        finally:
            connection.close()

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Jedna transakcja zapisu. Błąd wycofuje wszystkie zmiany."""
        connection = self.connect()
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def checkpoint(self) -> None:
        """Dopina dziennik WAL, żeby zapis na dysku był domknięty."""
        with self.transaction() as connection:
            connection.execute("PRAGMA wal_checkpoint(FULL)")


def execute(connection: sqlite3.Connection, sql: str, params: tuple = ()) -> sqlite3.Cursor:
    try:
        return connection.execute(sql, params)
    except sqlite3.Error:
        logger.exception("Błąd zapytania SQL")
        raise


def fetch_one(
    connection: sqlite3.Connection, sql: str, params: tuple = ()
) -> sqlite3.Row | None:
    return execute(connection, sql, params).fetchone()


def fetch_all(
    connection: sqlite3.Connection, sql: str, params: tuple = ()
) -> list[sqlite3.Row]:
    return list(execute(connection, sql, params).fetchall())

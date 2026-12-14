"""SQLite connection management for the order assistant."""

import sqlite3

from contextlib import contextmanager
from pathlib import Path
from typing import Iterator


PROJECT_ROOT = Path(__file__).resolve().parents[3]

DATABASE_PATH = PROJECT_ROOT / "data" / "runtime" / "industrial.db"

SCHEMA_PATH = Path(__file__).with_name("schema.sql")


@contextmanager
def get_connection(
    database_path: Path = DATABASE_PATH,
    *,
    read_only: bool = True,
) -> Iterator[sqlite3.Connection]:
    """Open and safely close a SQLite database connection."""

    if read_only:
        uri = database_path.resolve().as_uri() + "?mode=ro"

        connection = sqlite3.connect(
            uri,
            uri=True,
            timeout=5.0,
        )
    else:
        database_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        connection = sqlite3.connect(
            database_path,
            timeout=5.0,
        )

    try:
        connection.row_factory = sqlite3.Row

        connection.execute("PRAGMA foreign_keys = ON")

        if read_only:
            connection.execute("PRAGMA query_only = ON")

        yield connection

        if not read_only:
            connection.commit()

    except Exception:
        connection.rollback()
        raise

    finally:
        connection.close()


def initialize_database(
    database_path: Path = DATABASE_PATH,
) -> None:
    """Create the initial database schema."""

    schema = SCHEMA_PATH.read_text(encoding="utf-8")

    with get_connection(
        database_path,
        read_only=False,
    ) as connection:
        connection.executescript(
            "BEGIN IMMEDIATE;\n" + schema
        )

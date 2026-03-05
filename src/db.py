import sqlite3
from pathlib import Path
from typing import Iterator

from .config import DB_PATH, as_str


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """Return a SQLite connection with row access by column name."""

    path = db_path or DB_PATH
    conn = sqlite3.connect(as_str(path))
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    """Create tables if they do not exist."""

    cur = conn.cursor()

    cur.executescript(
        """
        CREATE TABLE IF NOT EXISTS employees (
            email TEXT PRIMARY KEY,
            full_name TEXT,
            practice TEXT,
            level TEXT,
            location TEXT
        );

        CREATE TABLE IF NOT EXISTS sessions (
            session_id TEXT PRIMARY KEY,
            user_email TEXT,
            started_at TEXT,
            ended_at TEXT,
            total_tokens INTEGER,
            total_requests INTEGER,
            FOREIGN KEY (user_email) REFERENCES employees(email)
        );

        CREATE TABLE IF NOT EXISTS events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id TEXT,
            ts TEXT,
            event_type TEXT,
            tokens_input INTEGER,
            tokens_output INTEGER,
            latency_ms REAL,
            raw_message TEXT,
            FOREIGN KEY (session_id) REFERENCES sessions(session_id)
        );
        """
    )

    conn.commit()


def yield_rows(cur: sqlite3.Cursor) -> Iterator[sqlite3.Row]:
    """Tiny helper to make returning rows from analytics a bit nicer."""

    row = cur.fetchone()
    while row is not None:
        yield row
        row = cur.fetchone()


if __name__ == "__main__":
    with get_connection() as connection:
        init_db(connection)

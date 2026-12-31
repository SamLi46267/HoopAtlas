from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Optional

DATA_DIR = Path(__file__).resolve().parent
DB_PATH = DATA_DIR / "nba_stats.db"
SCHEMA_PATH = DATA_DIR / "schema.sql"


def get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    path = db_path or DB_PATH
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    return conn


def migrate_schema(conn: sqlite3.Connection) -> None:
    cols = {r["name"] for r in conn.execute("PRAGMA table_info(players)").fetchall()}
    for col, col_type in [
        ("draft_year", "INTEGER"),
        ("draft_round", "INTEGER"),
        ("draft_pick", "INTEGER"),
    ]:
        if col not in cols:
            conn.execute(f"ALTER TABLE players ADD COLUMN {col} {col_type}")
    conn.commit()


def init_db(db_path: Optional[Path] = None) -> None:
    conn = get_connection(db_path)
    try:
        schema_sql = SCHEMA_PATH.read_text(encoding="utf-8")
        conn.executescript(schema_sql)
        migrate_schema(conn)
        conn.commit()
    finally:
        conn.close()


def set_meta(conn: sqlite3.Connection, key: str, value: str) -> None:
    conn.execute(
        "INSERT INTO meta (key, value) VALUES (?, ?) ON CONFLICT(key) DO UPDATE SET value=excluded.value",
        (key, value),
    )


def get_meta(conn: sqlite3.Connection, key: str, default: str = "") -> str:
    row = conn.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
    return str(row["value"]) if row else default

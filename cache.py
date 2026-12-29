import json
import sqlite3
import time
from pathlib import Path

DB_PATH = Path(__file__).parent / "market_cache.db"
DEFAULT_TTL_SECONDS = 300  # 5 minutes


def _get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db() -> None:
    with _get_conn() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS ticker_cache (
                symbol TEXT PRIMARY KEY,
                payload TEXT NOT NULL,
                expires_at REAL NOT NULL
            )
            """
        )


def get_cached_ticker(symbol: str) -> dict | None:
    """Return cached ticker dict if present and unexpired, else None."""
    symbol = symbol.strip().upper()
    with _get_conn() as conn:
        row = conn.execute(
            "SELECT payload, expires_at FROM ticker_cache WHERE symbol = ?",
            (symbol,),
        ).fetchone()

    if row and row[1] > time.time():
        return json.loads(row[0])
    return None


def set_cached_ticker(
    symbol: str, payload: dict, ttl_seconds: int = DEFAULT_TTL_SECONDS
) -> None:
    """Store ticker payload in SQLite with an expiration timestamp."""
    symbol = symbol.strip().upper()
    expires_at = time.time() + ttl_seconds
    with _get_conn() as conn:
        conn.execute(
            """
            INSERT OR REPLACE INTO ticker_cache (symbol, payload, expires_at)
            VALUES (?, ?, ?)
            """,
            (symbol, json.dumps(payload), expires_at),
        )


def clear_cache() -> None:
    """Delete all cached entries."""
    with _get_conn() as conn:
        conn.execute("DELETE FROM ticker_cache")
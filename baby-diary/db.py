import sqlite3
from pathlib import Path
from typing import Optional

DB_PATH = Path(__file__).parent / "baby_diary.db"


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn


def init_db() -> None:
    with _connect() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                text TEXT DEFAULT '',
                photo_filename TEXT DEFAULT '',
                created_at TEXT NOT NULL DEFAULT (datetime('now','localtime'))
            )
        """)


def get_all_records() -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT * FROM records ORDER BY date DESC, created_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def create_record(date: str, text: str, photo_filename: str = "") -> dict:
    with _connect() as conn:
        cur = conn.execute(
            "INSERT INTO records (date, text, photo_filename) VALUES (?, ?, ?)",
            (date, text, photo_filename),
        )
        row = conn.execute(
            "SELECT * FROM records WHERE id = ?", (cur.lastrowid,)
        ).fetchone()
    return dict(row)


def update_record(
    record_id: int,
    date: Optional[str] = None,
    text: Optional[str] = None,
    photo_filename: Optional[str] = None,
) -> Optional[dict]:
    with _connect() as conn:
        existing = conn.execute(
            "SELECT * FROM records WHERE id = ?", (record_id,)
        ).fetchone()
        if existing is None:
            return None

        new_date = date if date is not None else existing["date"]
        new_text = text if text is not None else existing["text"]
        new_photo = photo_filename if photo_filename is not None else existing["photo_filename"]

        conn.execute(
            "UPDATE records SET date=?, text=?, photo_filename=? WHERE id=?",
            (new_date, new_text, new_photo, record_id),
        )
        row = conn.execute(
            "SELECT * FROM records WHERE id = ?", (record_id,)
        ).fetchone()
    return dict(row)


def delete_record(record_id: int) -> Optional[str]:
    """Delete a record. Returns the photo_filename that needs cleanup, or None if not found."""
    with _connect() as conn:
        existing = conn.execute(
            "SELECT photo_filename FROM records WHERE id = ?", (record_id,)
        ).fetchone()
        if existing is None:
            return None
        conn.execute("DELETE FROM records WHERE id = ?", (record_id,))
    return existing["photo_filename"] or None

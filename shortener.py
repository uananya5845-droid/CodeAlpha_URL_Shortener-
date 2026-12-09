"""Database operations for short links."""

import sqlite3
from datetime import datetime, timezone

from database import get_db
from utils import generate_code


class AliasTakenError(Exception):
    """The requested custom alias is already in use."""


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def get_by_code(code):
    return get_db().execute(
        "SELECT * FROM urls WHERE short_code = ?", (code,)
    ).fetchone()


def create_short_url(original_url, alias=None, code_length=6):
    """Create (or reuse) a short link.

    Returns ``(row, created)`` where ``created`` is False when an existing
    automatically-generated link for the same URL was reused.
    """
    db = get_db()

    if alias:
        try:
            db.execute(
                "INSERT INTO urls (short_code, original_url, is_custom, created_at) "
                "VALUES (?, ?, 1, ?)",
                (alias, original_url, _now()),
            )
            db.commit()
        except sqlite3.IntegrityError:
            raise AliasTakenError(alias) from None
        return get_by_code(alias), True

    # No alias: reuse the existing auto-generated link for this URL if there is one.
    existing = db.execute(
        "SELECT * FROM urls WHERE original_url = ? AND is_custom = 0 "
        "ORDER BY id LIMIT 1",
        (original_url,),
    ).fetchone()
    if existing:
        return existing, False

    # Generate a random code; retry in the (very unlikely) event of a collision.
    for _attempt in range(10):
        code = generate_code(code_length)
        try:
            db.execute(
                "INSERT INTO urls (short_code, original_url, is_custom, created_at) "
                "VALUES (?, ?, 0, ?)",
                (code, original_url, _now()),
            )
            db.commit()
            return get_by_code(code), True
        except sqlite3.IntegrityError:
            db.rollback()
    raise RuntimeError("Could not generate a unique short code. Please try again.")


def record_click(code):
    db = get_db()
    db.execute(
        "UPDATE urls SET clicks = clicks + 1, last_clicked = ? WHERE short_code = ?",
        (_now(), code),
    )
    db.commit()


def list_links(limit=50):
    return get_db().execute(
        "SELECT * FROM urls ORDER BY id DESC LIMIT ?", (limit,)
    ).fetchall()


def delete_link(code):
    db = get_db()
    cursor = db.execute("DELETE FROM urls WHERE short_code = ?", (code,))
    db.commit()
    return cursor.rowcount > 0


def count_links():
    row = get_db().execute(
        "SELECT COUNT(*) AS total, COALESCE(SUM(clicks), 0) AS clicks FROM urls"
    ).fetchone()
    return row["total"], row["clicks"]

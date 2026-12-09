"""SQLite connection handling for the app."""

import os
import sqlite3

from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS urls (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    short_code    TEXT    NOT NULL UNIQUE,
    original_url  TEXT    NOT NULL,
    is_custom     INTEGER NOT NULL DEFAULT 0,
    clicks        INTEGER NOT NULL DEFAULT 0,
    created_at    TEXT    NOT NULL,
    last_clicked  TEXT
);
CREATE INDEX IF NOT EXISTS idx_urls_original ON urls (original_url);
"""


def get_db():
    """Return the SQLite connection for the current request (created on first use)."""
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(_error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Create the tables if they don't exist yet."""
    get_db().executescript(SCHEMA)
    get_db().commit()


def init_app(app):
    """Register database helpers with the Flask app."""
    os.makedirs(os.path.dirname(app.config["DATABASE"]), exist_ok=True)
    app.teardown_appcontext(close_db)
    with app.app_context():
        init_db()

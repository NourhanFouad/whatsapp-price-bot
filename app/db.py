"""SQLite storage: the price list, the conversations and the reply log.

The demo keeps everything in one small SQLite file so the whole thing can be
started, demonstrated and reset without any external service.
"""

import sqlite3
from pathlib import Path

import click
from flask import current_app, g


def get_db():
    if "db" not in g:
        g.db = sqlite3.connect(current_app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.execute("PRAGMA foreign_keys = ON")
    return g.db


def close_db(_exception=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def migrations_dir():
    return Path(current_app.root_path) / "migrations"


def applied_versions(db):
    db.execute(
        "CREATE TABLE IF NOT EXISTS schema_migrations ("
        " version TEXT PRIMARY KEY,"
        " applied_at TEXT NOT NULL DEFAULT (datetime('now')))"
    )
    return {row["version"] for row in db.execute("SELECT version FROM schema_migrations")}


def migrate():
    """Apply every migration that has not run yet."""
    db = get_db()
    applied = []
    for path in sorted(migrations_dir().glob("*.sql")):
        if path.stem in applied_versions(db):
            continue
        db.executescript(path.read_text(encoding="utf8"))
        db.execute("INSERT INTO schema_migrations (version) VALUES (?)", (path.stem,))
        db.commit()
        applied.append(path.stem)
    return applied


def init_db():
    return migrate()


@click.group("db")
def db_command():
    """Database migrations."""


@db_command.command("migrate")
def migrate_command():
    for version in migrate():
        click.echo(f"applied {version}")


def init_app(app):
    app.teardown_appcontext(close_db)
    app.cli.add_command(db_command)

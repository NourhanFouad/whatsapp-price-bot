"""Load the bundled sample price list, so the demo works on a fresh checkout."""

from pathlib import Path

import click
from flask import current_app

from .db import get_db
from .pricing import parse_price_list


def load_price_list(filename, payload):
    db = get_db()
    products, skipped = parse_price_list(filename, payload)
    db.execute("UPDATE products SET is_active = 0")
    for product in products:
        db.execute(
            "INSERT INTO products (sku, name_en, name_ar, aliases, price_cents, currency, unit, category) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (product["sku"], product["name_en"], product["name_ar"], product["aliases"],
             product["price_cents"], product["currency"], product["unit"], product["category"]),
        )
    db.execute(
        "INSERT INTO price_lists (filename, rows_imported, rows_skipped) VALUES (?, ?, ?)",
        (filename, len(products), skipped),
    )
    db.commit()
    return len(products), skipped


def register_cli(app):
    @app.cli.command("seed-demo")
    def seed_demo():
        """Import data/sample_price_list.csv."""
        path = Path(app.root_path).parent / "data" / "sample_price_list.csv"
        count, skipped = load_price_list(path.name, path.read_bytes())
        click.echo(f"imported {count} products, skipped {skipped}")

"""Uploading the price list and looking at what was imported."""

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for

from .db import get_db
from .pricing import parse_price_list

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.route("/price-list", methods=("GET", "POST"))
def price_list():
    db = get_db()
    if request.method == "POST":
        upload = request.files.get("file")
        if upload is None or not upload.filename:
            flash("Choose a CSV or Excel file first.", "error")
            return redirect(url_for("admin.price_list"))
        payload = upload.read()
        try:
            products, skipped = parse_price_list(upload.filename, payload)
        except ValueError as error:
            flash(str(error), "error")
            return redirect(url_for("admin.price_list"))
        if not products:
            flash("No usable rows in that file.", "error")
            return redirect(url_for("admin.price_list"))

        # A new file replaces the old list: prices that are gone must not linger.
        db.execute("UPDATE products SET is_active = 0")
        for product in products:
            existing = db.execute(
                "SELECT id FROM products WHERE sku != '' AND sku = ?", (product["sku"],)
            ).fetchone() if product["sku"] else None
            if existing:
                db.execute(
                    "UPDATE products SET name_en = ?, name_ar = ?, aliases = ?, price_cents = ?, "
                    "currency = ?, unit = ?, category = ?, is_active = 1, updated_at = datetime('now') "
                    "WHERE id = ?",
                    (product["name_en"], product["name_ar"], product["aliases"],
                     product["price_cents"], product["currency"], product["unit"],
                     product["category"], existing["id"]),
                )
            else:
                db.execute(
                    "INSERT INTO products (sku, name_en, name_ar, aliases, price_cents, currency, unit, category) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (product["sku"], product["name_en"], product["name_ar"], product["aliases"],
                     product["price_cents"], product["currency"], product["unit"],
                     product["category"]),
                )
        db.execute(
            "INSERT INTO price_lists (filename, rows_imported, rows_skipped) VALUES (?, ?, ?)",
            (upload.filename, len(products), skipped),
        )
        db.commit()
        flash(f"Imported {len(products)} products, skipped {skipped} row(s).", "success")
        return redirect(url_for("admin.price_list"))

    products = db.execute(
        "SELECT * FROM products WHERE is_active = 1 ORDER BY category, name_en"
    ).fetchall()
    last = db.execute("SELECT * FROM price_lists ORDER BY id DESC LIMIT 1").fetchone()
    return render_template("price_list.html", products=products, last=last)


@bp.get("/conversations")
def conversations():
    db = get_db()
    rows = db.execute(
        "SELECT c.*, COUNT(m.id) AS message_count, MAX(m.created_at) AS last_message_at "
        "FROM conversations c LEFT JOIN messages m ON m.conversation_id = c.id "
        "GROUP BY c.id ORDER BY last_message_id_sort DESC".replace(
            "last_message_id_sort", "c.id"
        )
    ).fetchall()
    return render_template("conversations.html", conversations=rows)

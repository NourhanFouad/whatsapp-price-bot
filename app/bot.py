"""The reply pipeline shared by the webhook and the simulator.

One function, `handle_message`, takes an inbound text and a WhatsApp id, writes
the conversation to the database and sends the replies. The webhook calls it
with a real payload; the simulator calls it with a browser request.
"""

from . import intents
from .db import get_db
from .whatsapp import CloudClient


def active_products(db):
    rows = db.execute(
        "SELECT * FROM products WHERE is_active = 1 ORDER BY name_en"
    ).fetchall()
    return [dict(row) for row in rows]


def conversation_for(db, wa_id, display_name=""):
    row = db.execute("SELECT * FROM conversations WHERE wa_id = ?", (wa_id,)).fetchone()
    if row is None:
        cur = db.execute(
            "INSERT INTO conversations (wa_id, display_name) VALUES (?, ?)",
            (wa_id, display_name),
        )
        db.commit()
        row = db.execute("SELECT * FROM conversations WHERE id = ?", (cur.lastrowid,)).fetchone()
    return row


def record(db, conversation_id, direction, kind, body, attachment="", intent=""):
    cur = db.execute(
        "INSERT INTO messages (conversation_id, direction, kind, body, attachment, intent) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (conversation_id, direction, kind, body, attachment, intent),
    )
    db.commit()
    return cur.lastrowid


def handle_message(text, wa_id="demo-customer", display_name="Demo customer", client=None,
                   price_list_url="", price_list_filename="price-list.csv", price_list=None):
    """Answer one inbound message. Returns the replies that were sent."""
    db = get_db()
    conversation = conversation_for(db, wa_id, display_name)
    record(db, conversation["id"], "in", "text", text, intent=intents.detect(text)["intent"])

    if price_list is None:
        price_list = price_list_filename
    replies = intents.compose(text, active_products(db), price_list=price_list)
    client = client or CloudClient()
    sent = []
    for reply in replies:
        attachment = reply.get("attachment") or ""
        if reply["kind"] == "document" and not attachment:
            # No file uploaded yet: answer in words instead of pretending to send one.
            reply = {
                "kind": "text",
                "body": "No price list has been uploaded yet, so I cannot send the file. Ask me for a product price instead.",
            }
        if reply["kind"] == "document":
            client.send_document(wa_id, f"{price_list_url}{attachment}", price_list_filename,
                                 reply["body"])
        else:
            client.send_text(wa_id, reply["body"])
        record(db, conversation["id"], "out", reply["kind"], reply["body"],
               attachment=reply.get("attachment", ""))
        sent.append(reply)
    return sent


def conversation_messages(wa_id):
    db = get_db()
    conversation = db.execute("SELECT * FROM conversations WHERE wa_id = ?", (wa_id,)).fetchone()
    if conversation is None:
        return []
    return db.execute(
        "SELECT * FROM messages WHERE conversation_id = ? ORDER BY id",
        (conversation["id"],),
    ).fetchall()

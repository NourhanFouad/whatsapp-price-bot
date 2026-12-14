"""A local chat page that runs the same reply pipeline as the webhook.

The page posts to /simulator/api/messages, which calls `handle_message` exactly
as the webhook does. Nothing about the reply logic is mocked: only the network
hop to Meta is skipped.
"""

from flask import Blueprint, jsonify, render_template, request

from .bot import conversation_messages, handle_message
from .db import get_db

bp = Blueprint("simulator", __name__)

DEMO_WA_ID = "201155500011"


@bp.get("/")
def index():
    return render_template("simulator.html")


@bp.get("/simulator/messages")
def messages():
    rows = conversation_messages(DEMO_WA_ID)
    return jsonify(
        {
            "messages": [
                {
                    "id": row["id"],
                    "direction": row["direction"],
                    "kind": row["kind"],
                    "body": row["body"],
                    "attachment": row["attachment"],
                    "intent": row["intent"],
                    "created_at": row["created_at"],
                }
                for row in rows
            ]
        }
    )


@bp.post("/simulator/messages")
def send():
    payload = request.get_json(silent=True) or {}
    text = (payload.get("text") or "").strip()
    if not text:
        return jsonify({"error": "Send some text."}), 400
    replies = handle_message(text, wa_id=DEMO_WA_ID, display_name="Demo customer")
    return jsonify({"replies": replies, "messages": _recent()}), 201


@bp.post("/simulator/reset")
def reset():
    db = get_db()
    db.execute(
        "DELETE FROM messages WHERE conversation_id IN "
        "(SELECT id FROM conversations WHERE wa_id = ?)",
        (DEMO_WA_ID,),
    )
    db.commit()
    return jsonify({"messages": []})


def _recent(limit=50):
    rows = conversation_messages(DEMO_WA_ID)
    return [
        {"direction": row["direction"], "kind": row["kind"], "body": row["body"],
         "attachment": row["attachment"]}
        for row in rows[-limit:]
    ]

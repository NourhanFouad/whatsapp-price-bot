"""The real WhatsApp Cloud API webhook.

GET  /webhook  verification handshake (hub.mode / hub.verify_token / hub.challenge)
POST /webhook  inbound messages and delivery statuses
"""

import logging

from flask import Blueprint, current_app, jsonify, request

from .bot import handle_message

bp = Blueprint("webhook", __name__)
log = logging.getLogger(__name__)


@bp.get("/webhook")
def verify():
    mode = request.args.get("hub.mode")
    token = request.args.get("hub.verify_token")
    challenge = request.args.get("hub.challenge", "")
    expected = current_app.config["WHATSAPP_VERIFY_TOKEN"]
    if mode == "subscribe" and token and token == expected:
        log.info("webhook verified")
        return challenge, 200, {"Content-Type": "text/plain"}
    log.warning("webhook verification refused (mode=%s)", mode)
    return "Verification failed", 403, {"Content-Type": "text/plain"}


def iter_messages(payload):
    """Yield (wa_id, name, text, message_id) from a Cloud API webhook body."""
    for entry in payload.get("entry", []) or []:
        for change in entry.get("changes", []) or []:
            value = change.get("value", {}) or {}
            contacts = {c.get("wa_id"): (c.get("profile", {}) or {}).get("name", "")
                        for c in value.get("contacts", []) or []}
            for message in value.get("messages", []) or []:
                wa_id = message.get("from", "")
                if not wa_id:
                    continue
                kind = message.get("type")
                text = ""
                if kind == "text":
                    text = (message.get("text", {}) or {}).get("body", "")
                elif kind == "button":
                    text = (message.get("button", {}) or {}).get("text", "")
                elif kind == "interactive":
                    interactive = message.get("interactive", {}) or {}
                    text = (
                        (interactive.get("button_reply", {}) or {}).get("title")
                        or (interactive.get("list_reply", {}) or {}).get("title")
                        or ""
                    )
                else:
                    text = f"[{kind} message received]"
                yield wa_id, contacts.get(wa_id, ""), text, message.get("id", "")


@bp.post("/webhook")
def receive():
    payload = request.get_json(silent=True) or {}
    handled = 0
    for wa_id, name, text, message_id in iter_messages(payload):
        handle_message(
            text,
            wa_id=wa_id,
            display_name=name,
            price_list_url=current_app.config.get("PUBLIC_BASE_URL", "") + "/price-list.csv",
            price_list_filename=current_app.config.get("PRICE_LIST_FILENAME", "price-list.csv"),
            price_list=current_app.config.get("PRICE_LIST_FILENAME", "price-list.csv"),
        )
        handled += 1
        log.info("handled message %s from %s", message_id, wa_id)
    # Meta wants a 200 quickly; unknown event shapes are acknowledged, not argued with.
    return jsonify({"status": "ok", "handled": handled}), 200

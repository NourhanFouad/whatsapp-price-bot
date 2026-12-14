"""The Cloud API webhook: the verification handshake and a real message POST."""

import json

VERIFY = "test-verify-token"


def cloud_payload(text="how much is coffee beans", wa_id="201155500011", message_id="wamid.TEST123"):
    """The shape Meta actually posts."""
    return {
        "object": "whatsapp_business_account",
        "entry": [
            {
                "id": "102290129340398",
                "changes": [
                    {
                        "value": {
                            "messaging_product": "whatsapp",
                            "metadata": {"display_phone_number": "201000000000",
                                         "phone_number_id": "1234567890"},
                            "contacts": [
                                {"profile": {"name": "Demo Customer"}, "wa_id": wa_id}
                            ],
                            "messages": [
                                {
                                    "from": wa_id,
                                    "id": message_id,
                                    "timestamp": "1730000000",
                                    "type": "text",
                                    "text": {"body": text},
                                }
                            ],
                        },
                        "field": "messages",
                    }
                ],
            }
        ],
    }


def test_verification_returns_the_challenge(client):
    response = client.get(
        "/webhook",
        query_string={"hub.mode": "subscribe", "hub.verify_token": VERIFY, "hub.challenge": "1158201444"},
    )
    assert response.status_code == 200
    assert response.data == b"1158201444"


def test_verification_with_a_wrong_token_is_refused(client):
    response = client.get(
        "/webhook",
        query_string={"hub.mode": "subscribe", "hub.verify_token": "nope", "hub.challenge": "1"},
    )
    assert response.status_code == 403


def test_verification_without_a_mode_is_refused(client):
    response = client.get("/webhook", query_string={"hub.verify_token": VERIFY, "hub.challenge": "1"})
    assert response.status_code == 403


def test_inbound_text_gets_an_answer(client, db):
    response = client.post("/webhook", json=cloud_payload())
    assert response.status_code == 200
    assert response.get_json()["handled"] == 1

    conversation = db.execute("SELECT * FROM conversations WHERE wa_id = ?",
                              ("201155500011",)).fetchone()
    assert conversation is not None
    assert conversation["display_name"] == "Demo Customer"
    messages = db.execute(
        "SELECT * FROM messages WHERE conversation_id = ? ORDER BY id", (conversation["id"],)
    ).fetchall()
    assert [m["direction"] for m in messages] == ["in", "out"]
    assert "Coffee Beans 1kg" in messages[1]["body"]
    assert messages[0]["intent"] == "price"


def test_arabic_message_over_the_webhook(client, db):
    client.post("/webhook", json=cloud_payload(text="بكام الشاي"))
    out = db.execute("SELECT body FROM messages WHERE direction = 'out' ORDER BY id DESC LIMIT 1").fetchone()
    assert "Black Tea 500g" in out["body"]


def test_status_callbacks_are_acknowledged_without_a_reply(client, db):
    payload = {
        "object": "whatsapp_business_account",
        "entry": [{"id": "1", "changes": [{"value": {
            "messaging_product": "whatsapp",
            "statuses": [{"id": "wamid.X", "status": "delivered", "recipient_id": "201155500011"}],
        }, "field": "messages"}]}],
    }
    response = client.post("/webhook", json=payload)
    assert response.status_code == 200
    assert response.get_json()["handled"] == 0
    assert db.execute("SELECT COUNT(*) AS n FROM messages").fetchone()["n"] == 0


def test_an_unknown_shape_does_not_crash(client):
    response = client.post("/webhook", json={"object": "whatsapp_business_account"})
    assert response.status_code == 200


def test_document_reply_is_recorded_with_the_attachment(client, db):
    client.post("/webhook", json=cloud_payload(text="send me the price list"))
    out = db.execute("SELECT * FROM messages WHERE direction = 'out' ORDER BY id DESC LIMIT 1").fetchone()
    assert out["kind"] == "document"
    assert out["attachment"] == "price-list.csv"

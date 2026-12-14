"""The simulator page drives the same pipeline as the webhook."""


def send(client, text):
    return client.post("/simulator/messages", json={"text": text})


def test_page_loads(client):
    page = client.get("/")
    assert page.status_code == 200
    assert b"Nour Fresh Market" in page.data


def test_greeting_then_price_question(client, db):
    send(client, "Hello")
    response = send(client, "How much is the coffee beans?")
    assert response.status_code == 201
    body = response.get_json()["messages"][-1]["body"]
    assert "Coffee Beans 1kg" in body
    assert "450" in body


def test_unknown_product_gets_the_fallback(client):
    response = send(client, "do you have saffron?")
    body = response.get_json()["messages"][-1]["body"]
    assert "could not find" in body


def test_price_list_request_shows_a_document_bubble(client):
    response = send(client, "send me the price list")
    last = response.get_json()["messages"][-1]
    assert last["kind"] == "document"
    assert last["attachment"] == "price-list.csv"


def test_empty_message_is_rejected(client):
    assert client.post("/simulator/messages", json={"text": "  "}).status_code == 400


def test_history_and_reset(client):
    send(client, "Hello")
    assert len(client.get("/simulator/messages").get_json()["messages"]) >= 2
    client.post("/simulator/reset")
    assert client.get("/simulator/messages").get_json()["messages"] == []


def test_simulator_and_webhook_share_one_conversation_store(client, db):
    send(client, "Hello")
    rows = db.execute("SELECT COUNT(*) AS n FROM conversations").fetchone()["n"]
    assert rows == 1

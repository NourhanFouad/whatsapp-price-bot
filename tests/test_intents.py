"""Intent detection and the replies it produces."""

from app import intents

PRODUCTS = [
    {"name_en": "Coffee Beans 1kg", "name_ar": "بن محمص ١ كيلو", "aliases": "coffee|بن",
     "price_cents": 45000, "currency": "EGP", "unit": "kg", "sku": "COF-001", "category": "Drinks"},
    {"name_en": "Black Tea 500g", "name_ar": "شاي اسود", "aliases": "tea|شاي",
     "price_cents": 9550, "currency": "EGP", "unit": "pack", "sku": "TEA-010", "category": "Drinks"},
]


def reply(text, price_list="price-list.csv"):
    return intents.compose(text, PRODUCTS, price_list=price_list)


def test_greeting_gets_a_welcome():
    assert intents.detect("hello")["intent"] == "greeting"
    assert "Welcome" in reply("hello")[0]["body"]


def test_arabic_greeting_is_recognised():
    assert intents.detect("السلام عليكم")["intent"] == "greeting"


def test_price_question_answers_with_the_price():
    body = reply("how much is coffee beans")[0]["body"]
    assert "Coffee Beans 1kg" in body
    assert "450" in body


def test_arabic_price_question_answers():
    body = reply("بكام الشاي")[0]["body"]
    assert "Black Tea 500g" in body
    assert "95.5" in body


def test_unknown_product_gets_a_fallback_with_examples():
    body = reply("how much is saffron")[0]["body"]
    assert "could not find" in body
    assert "Coffee Beans 1kg" in body


def test_price_list_request_returns_a_document():
    replies = reply("send me the price list")
    assert replies[0]["kind"] == "document"
    assert replies[0]["attachment"] == "price-list.csv"


def test_arabic_price_list_request_returns_a_document():
    assert reply("ابعتلي قائمة الاسعار")[0]["kind"] == "document"


def test_no_price_list_uploaded_says_so():
    replies = reply("send me the price list", price_list="")
    assert replies[0]["kind"] == "text"
    assert "No price list" in replies[0]["body"]


def test_thanks_and_human_requests():
    assert intents.detect("شكرا")["intent"] == "thanks"
    assert intents.detect("I want to talk to a human")["intent"] == "human"


def test_empty_message_gets_a_hint():
    assert intents.detect("")["intent"] == "empty"
    assert "product name" in reply("")[0]["body"]

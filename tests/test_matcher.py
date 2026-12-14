"""Matching: Arabic, English, aliases, typos and honest misses."""

from app import matcher

PRODUCTS = [
    {"name_en": "Coffee Beans 1kg", "name_ar": "بن محمص ١ كيلو", "aliases": "beans|coffee|بن", "sku": "COF-001"},
    {"name_en": "Turkish Coffee 250g", "name_ar": "بن تركي ٢٥٠ جرام", "aliases": "turkish|تركي", "sku": "COF-002"},
    {"name_en": "Black Tea 500g", "name_ar": "شاي اسود ٥٠٠ جرام", "aliases": "tea|شاي", "sku": "TEA-010"},
    {"name_en": "Full Cream Milk 1L", "name_ar": "لبن كامل الدسم ١ لتر", "aliases": "milk|لبن", "sku": "DAI-020"},
]


def best(query):
    matches = matcher.best_matches(query, PRODUCTS)
    return matches[0][0]["name_en"] if matches else None


def test_english_name_matches():
    assert best("how much is the coffee beans") == "Coffee Beans 1kg"


def test_arabic_name_matches():
    assert best("بكام بن تركي") == "Turkish Coffee 250g"


def test_arabic_without_hamza_and_with_ta_marbuta():
    assert best("عايز اعرف سعر الشاى") == "Black Tea 500g"


def test_alias_matches():
    assert best("milk price") == "Full Cream Milk 1L"


def test_typo_still_matches():
    assert best("cofee beens") == "Coffee Beans 1kg"


def test_unknown_product_returns_nothing():
    assert best("saffron") is None


def test_normalisation_folds_arabic_letters():
    assert matcher.normalize("أحمد") == matcher.normalize("احمد")
    assert matcher.normalize("شايٌ") == "شاي"
    assert matcher.normalize("بنّ") == "بن"


def test_stopwords_are_dropped_from_tokens():
    assert "price" not in matcher.tokens("what is the price of milk")

"""Arabic/English normalisation and fuzzy product matching.

WhatsApp customers type quickly and informally: "بكام البن", "how much coffee",
"price of the cofee machine". Matching therefore compares normalised text, not
raw strings, and scores a product on its English name, Arabic name and any
aliases the price list carries.
"""

import re
import unicodedata
from difflib import SequenceMatcher

# Arabic diacritics (tashkeel), tatweel and the Quranic marks nobody types.
_DIACRITICS = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
_PUNCTUATION = re.compile(r"[^\w\s\u0600-\u06FF]+", re.UNICODE)
_WHITESPACE = re.compile(r"\s+")

ARABIC_FOLD = {
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا",
    "ى": "ي", "ئ": "ي", "ؤ": "و", "ة": "ه",
    "گ": "ك", "پ": "ب", "چ": "ج", "ڤ": "ف",
}

# Words that carry no product meaning on their own.
STOPWORDS = {
    "the", "a", "an", "of", "for", "is", "how", "much", "price", "cost",
    "please", "pls", "plz", "hi", "hello", "hey", "sir", "madam", "do", "you",
    "have", "want", "need", "i", "me", "my", "and", "to", "with", "any",
    "من", "في", "على", "عن", "هو", "هي", "ده", "دي", "دا", "ايه", "إيه",
    "كام", "بكام", "سعر", "اسعار", "أسعار", "السعر", "لو", "سمحت", "من فضلك",
    "عايز", "عاوز", "محتاج", "عندكم", "عندك", "فيه", "في", "ال", "و",
    "اعرف", "عارف", "ممكن", "ياريت", "بليز", "بس", "هو", "هي", "انا", "أنا",
}


def normalize(text):
    """Fold a string to a comparable form: no diacritics, no punctuation."""
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", text).strip().lower()
    text = _DIACRITICS.sub("", text)
    text = "".join(ARABIC_FOLD.get(char, char) for char in text)
    text = _PUNCTUATION.sub(" ", text)
    return _WHITESPACE.sub(" ", text).strip()


def stem(token):
    """Light Arabic stemming: drop a leading 'ال' so 'الشاي' meets 'شاي'."""
    if len(token) > 3 and token.startswith("ال"):
        return token[2:]
    return token


def tokens(text):
    """Content words of a message, with the noise removed."""
    words = [stem(word) for word in normalize(text).split() if word]
    content = [word for word in words if word not in STOPWORDS and len(word) > 1]
    return content or words


def _ratio(left, right):
    return SequenceMatcher(None, left, right).ratio()


def score(query, candidate):
    """How well one candidate string answers the query, from 0 to 1."""
    query_norm = normalize(query)
    candidate_norm = normalize(candidate)
    if not query_norm or not candidate_norm:
        return 0.0
    if query_norm == candidate_norm:
        return 1.0

    # A whole-phrase hit is the strongest signal after an exact match.
    if query_norm in candidate_norm:
        coverage = len(query_norm) / len(candidate_norm)
        return 0.72 + 0.2 * coverage

    query_tokens = tokens(query)
    candidate_tokens = set(tokens(candidate))
    if not candidate_tokens:
        return 0.0
    if query_tokens:
        hits = 0
        for token in query_tokens:
            if token in candidate_tokens:
                hits += 1
            elif any(_ratio(token, other) >= 0.78 for other in candidate_tokens):
                hits += 0.8
        token_score = hits / len(query_tokens)
    else:
        token_score = 0.0

    return max(token_score * 0.9, _ratio(query_norm, candidate_norm) * 0.7)


def best_matches(query, products, limit=3, threshold=0.62):
    """Rank products for a query. Returns [(product, score)] best first."""
    scored = []
    for product in products:
        fields = [product["name_en"], product["name_ar"]]
        fields += [alias.strip() for alias in (product.get("aliases") or "").split("|") if alias]
        best = max(score(query, field) for field in fields if field)
        if best >= threshold:
            scored.append((product, round(best, 3)))
    scored.sort(key=lambda pair: (-pair[1], pair[0]["name_en"] or ""))
    return scored[:limit]

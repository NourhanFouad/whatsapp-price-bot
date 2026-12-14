"""What the customer wants, and what to answer.

Six intents are enough for a price list bot: greeting, a price question, a
request for the whole list, thanks, a request for a human, and everything else
(which gets the short menu rather than silence).
"""

import re

from . import matcher

GREETINGS = {
    "hi", "hello", "hey", "good morning", "good evening", "salam", "salaam",
    "السلام عليكم", "سلام", "مرحبا", "مرحباً", "اهلا", "أهلا", "هاي", "صباح الخير",
    "مساء الخير", "ازيك", "إزيك", "ازيكم",
}
THANKS = {"thanks", "thank you", "shukran", "شكرا", "شكراً", "متشكر", "تسلم", "ميرسي"}
HUMAN = {"human", "agent", "someone", "call me", "موظف", "حد يرد", "اكلم مين", "اتكلم مع حد"}
LIST_WORDS = {
    "list", "price list", "prices", "catalog", "catalogue", "menu", "sheet",
    "قائمة", "قائمه", "الاسعار", "الأسعار", "لستة", "قائمة الاسعار", "ابعتلي القائمة",
    "بعتلي الاسعار", "كل الاسعار", "الليستة",
}
PRICE_HINTS = {
    "how much", "price", "cost", "بكام", "كام", "سعر", "بكم", "الاسعار", "أسعار",
}

PRICE_LIST_TRIGGERS = re.compile(
    r"(price\s*list|catalog|catalogue|full\s+list|send.*(list|prices)|"
    r"قائمه?\s*الاسعار|قائمه?\s*الأسعار|ابعت.*(قائمه|قائمه|اسعار|أسعار)|"
    r"بعت.*(اسعار|أسعار|قائمه)|كل\s*الاسعار|الليسته|لستة\s*الاسعار)",
    re.IGNORECASE,
)


def _words(text):
    return set(matcher.normalize(text).split())


def detect(text):
    """Return {'intent': ..., 'query': ...} for one incoming message."""
    raw = (text or "").strip()
    if not raw:
        return {"intent": "empty", "query": ""}

    normalised = matcher.normalize(raw)
    words = _words(raw)

    if PRICE_LIST_TRIGGERS.search(raw) or normalised in {matcher.normalize(w) for w in LIST_WORDS}:
        return {"intent": "price_list", "query": ""}

    if normalised in {matcher.normalize(g) for g in GREETINGS} or words & {
        matcher.normalize(g) for g in GREETINGS
    }:
        if len(normalised.split()) <= 4:
            return {"intent": "greeting", "query": ""}

    if words & {matcher.normalize(t) for t in THANKS}:
        return {"intent": "thanks", "query": ""}

    if normalised in {matcher.normalize(h) for h in HUMAN} or words & {
        matcher.normalize(h) for h in HUMAN
    }:
        return {"intent": "human", "query": ""}

    if words & {matcher.normalize(p) for p in PRICE_HINTS}:
        return {"intent": "price", "query": _strip_price_words(raw)}

    # No price word: still try it as a product name, that is how people type.
    return {"intent": "price", "query": _strip_price_words(raw)}


QUESTION_FILLER = {
    "do you have", "do you sell", "have you got", "is there", "are there", "i want",
    "i need", "can i get", "any", "got any", "هل عندكم", "عندكم", "فيه", "في عندكم",
}


def _strip_price_words(text):
    """'how much is the coffee' -> 'coffee', 'do you have saffron' -> 'saffron'."""
    cleaned = text
    fillers = PRICE_HINTS | QUESTION_FILLER | {"is", "the", "of", "please", "لو سمحت", "كام", "بكام"}
    for phrase in sorted(fillers, key=len, reverse=True):
        # Whole words only: stripping "of" must not turn "coffee" into "c fee".
        pattern = r"(?<![A-Za-z\u0600-\u06FF])" + re.escape(phrase) + r"(?![A-Za-z\u0600-\u06FF])"
        cleaned = re.sub(pattern, " ", cleaned, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", cleaned).strip(" ?.!،؟") or text


def format_price(product):
    amount = product["price_cents"] / 100
    text = f"{amount:,.2f}".rstrip("0").rstrip(".")
    unit = f" / {product['unit']}" if product["unit"] and product["unit"] != "piece" else ""
    return f"{text} {product['currency']}{unit}"


def product_line(product):
    return f"*{product['name_en']}* — {format_price(product)}"


def compose(text, products, price_list=None):
    """Turn one message into a list of replies.

    Each reply is {'kind': 'text'|'document', 'body': str, 'attachment': str}.
    """
    decision = detect(text)

    if decision["intent"] == "greeting":
        return [
            {
                "kind": "text",
                "body": (
                    "Hello! Welcome to *Nour Fresh Market*.\n"
                    "Send a product name to get its price, or send *list* and I will send "
                    "you the full price list."
                ),
            }
        ]

    if decision["intent"] == "price_list":
        if not price_list:
            return [
                {
                    "kind": "text",
                    "body": "No price list has been uploaded yet, so I cannot send the file. "
                            "Ask me for a product price instead.",
                }
            ]
        return [
            {
                "kind": "document",
                "body": "Here is our full price list. Prices are in EGP.",
                "attachment": price_list or "",
            }
        ]

    if decision["intent"] == "thanks":
        return [{"kind": "text", "body": "You are welcome! Anything else you need a price for?"}]

    if decision["intent"] == "human":
        return [
            {
                "kind": "text",
                "body": "I will ask a colleague to reply here. In the meantime, send a product name and I can tell you the price.",
            }
        ]

    if decision["intent"] == "empty":
        return [{"kind": "text", "body": "Send a product name and I will tell you the price."}]

    matches = matcher.best_matches(decision["query"], products, limit=3)
    if not matches:
        suggestions = ", ".join(p["name_en"] for p in products[:4]) if products else ""
        body = f"Sorry, I could not find *{decision['query']}* in the price list."
        if suggestions:
            body += f"\nWe do have: {suggestions}. Send one of those, or send *list* for the whole file."
        else:
            body += " Send *list* and I will send you the full file."
        return [{"kind": "text", "body": body}]

    best, best_score = matches[0]
    lines = [product_line(best)]
    if best["sku"]:
        lines.append(f"Code: {best['sku']}")
    if best["category"]:
        lines.append(f"Category: {best['category']}")
    alternatives = [product for product, score in matches[1:] if score >= best_score - 0.12]
    if alternatives:
        lines.append("")
        lines.append("Did you mean one of these?")
        lines.extend(product_line(product) for product in alternatives)
    lines.append("")
    lines.append("Send *list* for the full price list.")
    return [{"kind": "text", "body": "\n".join(lines)}]

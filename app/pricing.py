"""Reading a price list out of a CSV or Excel file.

Column names are matched loosely, in English or Arabic, because the file comes
from the shop, not from us. Anything unreadable is skipped and counted, never
invented.
"""

import csv
import io
import re

COLUMN_ALIASES = {
    "name_en": {"name", "name_en", "english name", "product", "product name", "item",
                "item name", "اسم", "الاسم", "الصنف", "اسم الصنف"},
    "name_ar": {"name_ar", "arabic name", "arabic", "الاسم بالعربي", "الاسم العربي"},
    "sku": {"sku", "code", "item code", "product code", "كود", "الكود"},
    "price": {"price", "price_cents", "amount", "unit price", "سعر", "السعر", "سعر الوحدة"},
    "currency": {"currency", "ccy", "العملة"},
    "unit": {"unit", "uom", "الوحدة", "وحدة"},
    "category": {"category", "group", "type", "الفئة", "التصنيف", "القسم"},
    "aliases": {"aliases", "alias", "keywords", "search terms", "مرادفات", "كلمات"},
}

MONEY = re.compile(r"[-+]?\d[\d\s,.]*")


def _clean(value):
    if value is None:
        return ""
    return str(value).strip()


def parse_price(value):
    """Turn '1,250.50', '1250.5 EGP' or 1250 into piastres (cents)."""
    text = _clean(value)
    if not text:
        raise ValueError("empty price")
    match = MONEY.search(text.replace("\u00a0", " "))
    if not match:
        raise ValueError(f"no number in {text!r}")
    number = match.group(0).replace(" ", "").replace(",", "")
    # '1.250,50' style is not expected here; treat the last separator as decimal.
    if number.count(".") > 1:
        parts = number.split(".")
        number = "".join(parts[:-1]) + "." + parts[-1]
    return int(round(float(number) * 100))


def map_columns(header):
    """{field: column index} for the columns we recognise."""
    mapping = {}
    for index, raw in enumerate(header):
        label = _clean(raw).lower()
        for field, names in COLUMN_ALIASES.items():
            if label in names and field not in mapping:
                mapping[field] = index
    return mapping


def read_rows(filename, payload):
    """Return (header, rows) from a CSV or XLSX file's bytes."""
    lower = (filename or "").lower()
    if lower.endswith((".xlsx", ".xlsm")):
        from openpyxl import load_workbook

        workbook = load_workbook(io.BytesIO(payload), read_only=True, data_only=True)
        sheet = workbook.active
        rows = [list(row) for row in sheet.iter_rows(values_only=True)]
        if not rows:
            return [], []
        return [_clean(cell) for cell in rows[0]], rows[1:]
    if lower.endswith(".csv") or lower.endswith(".txt"):
        text = payload.decode("utf-8-sig", errors="replace")
        reader = csv.reader(io.StringIO(text))
        rows = [row for row in reader]
        if not rows:
            return [], []
        return [_clean(cell) for cell in rows[0]], rows[1:]
    raise ValueError("Only .csv and .xlsx files are supported.")


def parse_price_list(filename, payload):
    """Return (products, skipped) where products are dicts ready for the DB."""
    header, rows = read_rows(filename, payload)
    if not header:
        return [], 0
    mapping = map_columns(header)
    if "name_en" not in mapping and "name_ar" not in mapping:
        raise ValueError("The file needs a product name column.")
    if "price" not in mapping:
        raise ValueError("The file needs a price column.")

    products = []
    skipped = 0
    for row in rows:
        def cell(field):
            index = mapping.get(field)
            if index is None or index >= len(row):
                return ""
            return _clean(row[index])

        name_en = cell("name_en") or cell("name_ar")
        name_ar = cell("name_ar")
        if not name_en and not name_ar:
            skipped += 1
            continue
        try:
            price_cents = parse_price(cell("price"))
        except ValueError:
            skipped += 1
            continue
        products.append(
            {
                "sku": cell("sku"),
                "name_en": name_en or name_ar,
                "name_ar": name_ar,
                "aliases": cell("aliases"),
                "price_cents": price_cents,
                "currency": cell("currency") or "EGP",
                "unit": cell("unit") or "piece",
                "category": cell("category"),
            }
        )
    return products, skipped

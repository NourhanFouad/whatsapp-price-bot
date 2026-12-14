"""Reading price lists from CSV and Excel."""

import io

from openpyxl import Workbook

from app.pricing import map_columns, parse_price, parse_price_list


def test_csv_with_english_headers():
    csv_bytes = (
        "name,price,unit,category\n"
        "Olive Oil 750ml,320.00,bottle,Pantry\n"
        "Rice 1kg,55,kg,Pantry\n"
    ).encode()
    products, skipped = parse_price_list("list.csv", csv_bytes)
    assert skipped == 0
    assert products[0]["name_en"] == "Olive Oil 750ml"
    assert products[0]["price_cents"] == 32000
    assert products[1]["price_cents"] == 5500


def test_csv_with_arabic_headers():
    csv_bytes = (
        "اسم الصنف,السعر,الوحدة\n"
        "بن تركي,120.00,علبة\n"
    ).encode("utf-8")
    products, skipped = parse_price_list("قائمة.csv", csv_bytes)
    assert skipped == 0
    assert products[0]["name_en"] == "بن تركي"
    assert products[0]["price_cents"] == 12000


def test_xlsx_is_read():
    workbook = Workbook()
    sheet = workbook.active
    sheet.append(["sku", "name_en", "name_ar", "price", "unit"])
    sheet.append(["COF-1", "Coffee Beans", "بن", 450, "kg"])
    buffer = io.BytesIO()
    workbook.save(buffer)
    products, skipped = parse_price_list("list.xlsx", buffer.getvalue())
    assert skipped == 0
    assert products[0]["name_en"] == "Coffee Beans"
    assert products[0]["price_cents"] == 45000


def test_price_formats_are_parsed():
    assert parse_price("1,250.50") == 125050
    assert parse_price("95.5 EGP") == 9550
    assert parse_price(450) == 45000


def test_rows_without_a_price_are_skipped_not_invented():
    csv_bytes = (
        "name,price\n"
        "Good Row,10\n"
        "No Price,\n"
        "Bad Price,abc\n"
    ).encode()
    products, skipped = parse_price_list("list.csv", csv_bytes)
    assert len(products) == 1
    assert skipped == 2


def test_missing_price_column_is_an_error():
    csv_bytes = "name,unit\nSomething,kg\n".encode()
    try:
        parse_price_list("list.csv", csv_bytes)
    except ValueError as error:
        assert "price" in str(error).lower()
    else:
        raise AssertionError("expected a ValueError")


def test_column_mapping_accepts_mixed_case():
    mapping = map_columns(["Name", "PRICE", "Unit"])
    assert mapping["name_en"] == 0
    assert mapping["price"] == 1

import pytest

from app import create_app
from app.db import get_db, init_db
from app.seed import load_price_list

VERIFY_TOKEN = "test-verify-token"


@pytest.fixture
def app(tmp_path):
    app = create_app(
        {
            "TESTING": True,
            "DATABASE": str(tmp_path / "test.sqlite"),
            "UPLOAD_DIR": str(tmp_path / "uploads"),
            "SECRET_KEY": "test-key",
            "WHATSAPP_VERIFY_TOKEN": VERIFY_TOKEN,
        }
    )
    with app.app_context():
        init_db()
        csv_bytes = (
            "sku,name_en,name_ar,aliases,price,currency,unit,category\n"
            "COF-001,Coffee Beans 1kg,بن محمص ١ كيلو,beans|coffee|بن,450.00,EGP,kg,Drinks\n"
            "TEA-010,Black Tea 500g,شاي اسود ٥٠٠ جرام,tea|شاي,95.50,EGP,pack,Drinks\n"
            "DAI-020,Full Cream Milk 1L,لبن كامل الدسم ١ لتر,milk|لبن,42.00,EGP,litre,Dairy\n"
            "BAK-030,Sourdough Bread,عيش ساوردو,bread|عيش,35.00,EGP,loaf,Bakery\n"
        ).encode("utf-8")
        load_price_list("sample.csv", csv_bytes)
    yield app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def db(app):
    with app.app_context():
        yield get_db()

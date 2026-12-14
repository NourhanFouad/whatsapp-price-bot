import os

from flask import Flask, redirect, url_for

from . import db
from .whatsapp import CloudClient


def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "demo-key-not-for-production"),
        DATABASE=os.path.join(app.instance_path, "pricebot.sqlite"),
        UPLOAD_DIR=os.path.join(app.instance_path, "uploads"),
        WHATSAPP_VERIFY_TOKEN=os.environ.get("WHATSAPP_VERIFY_TOKEN", "demo-verify-token"),
        WHATSAPP_TOKEN=os.environ.get("WHATSAPP_TOKEN", ""),
        WHATSAPP_PHONE_NUMBER_ID=os.environ.get("WHATSAPP_PHONE_NUMBER_ID", ""),
        PUBLIC_BASE_URL=os.environ.get("PUBLIC_BASE_URL", "http://127.0.0.1:5005"),
        PRICE_LIST_FILENAME="price-list.csv",
    )
    if test_config is not None:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)

    db.init_app(app)
    app.before_request(lambda: None)

    from . import admin, simulator, webhook
    from .seed import register_cli

    app.register_blueprint(webhook.bp)
    app.register_blueprint(simulator.bp)
    app.register_blueprint(admin.bp)

    register_cli(app)

    @app.context_processor
    def inject_client():
        return {
            "wa_client": CloudClient(
                token=app.config["WHATSAPP_TOKEN"],
                phone_number_id=app.config["WHATSAPP_PHONE_NUMBER_ID"],
            )
        }

    @app.get("/health")
    def health():
        return {"status": "ok"}

    return app

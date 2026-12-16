import os
from flask import Flask
from .db import init_db
from .routes import bp

def create_app(test_config=None):
    app = Flask(__name__, instance_relative_config=True)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("SECRET_KEY", "badilisha-hii-siri-kabla-ya-uzalishaji"),
        DATABASE=os.path.join(app.instance_path, "biashara.sqlite3"),
        CURRENCY="TZS",
        BUSINESS_NAME="Biashara Yangu",
        TAX_RATE=18.0,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    if test_config:
        app.config.update(test_config)
    os.makedirs(app.instance_path, exist_ok=True)
    init_db(app)
    app.register_blueprint(bp)
    return app

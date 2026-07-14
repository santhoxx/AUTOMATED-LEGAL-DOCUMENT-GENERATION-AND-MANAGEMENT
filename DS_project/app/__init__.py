import os
import logging
from flask import Flask
from flask_login import LoginManager
from app.config import Config
from app.models import db, User

logger = logging.getLogger(__name__)

login_manager = LoginManager()
login_manager.login_view = "auth.login"
login_manager.login_message_category = "info"


@login_manager.user_loader
def load_user(user_id):
    # FIX: Use SQLAlchemy 2.x compatible db.session.get() (already correct)
    return db.session.get(User, int(user_id))


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Configure logging
    logging.basicConfig(
        level=logging.INFO,
        format="[%(asctime)s] %(levelname)s in %(module)s: %(message)s",
    )

    # Auto-create MySQL Database if missing (prevents unknown database crashes)
    db_uri = app.config.get("SQLALCHEMY_DATABASE_URI", "")
    if db_uri.startswith("mysql"):
        try:
            import pymysql
            # FIX: Use urllib.parse properly to handle passwords containing '@' or ':'
            from urllib.parse import urlparse, unquote

            parsed = urlparse(db_uri)
            dbname = parsed.path.lstrip("/")
            host = parsed.hostname or "localhost"
            port = parsed.port or 3306
            user = unquote(parsed.username or "root")
            password = unquote(parsed.password or "")

            conn = pymysql.connect(host=host, port=port, user=user, password=password)
            with conn.cursor() as cursor:
                cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{dbname}`")
            conn.commit()
            conn.close()
            logger.info("[Database Setup] MySQL database '%s' verified/created.", dbname)
        except Exception as e:
            logger.warning("[Database Setup] MySQL database pre-creation warning: %s", e)

    # Initialize DB & Login Manager
    db.init_app(app)
    login_manager.init_app(app)

    # Ensure static upload path exists
    upload_folder = app.config.get("UPLOAD_FOLDER", "")
    if upload_folder:
        os.makedirs(upload_folder, exist_ok=True)

    # Register Blueprints
    from app.routes.auth import auth_bp
    from app.routes.dashboard import dashboard_bp
    from app.routes.document import document_bp
    from app.routes.ai_chat import ai_chat_bp
    from app.routes.admin import admin_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(document_bp)
    app.register_blueprint(ai_chat_bp)
    app.register_blueprint(admin_bp)

    # Create tables automatically for local setup
    with app.app_context():
        db.create_all()
        logger.info("[Database Setup] SQLAlchemy tables verified/created.")

        # Auto-seed admin user if no admin exists
        # FIX: Wrap in try/except with rollback for safe transaction handling
        try:
            from sqlalchemy import select
            admin_exists = db.session.execute(
                select(User).filter_by(role="Admin")
            ).scalar_one_or_none()
            if admin_exists is None:
                admin = User(  # type: ignore[call-arg]
                    username="admin",
                    email="admin@legaldocgen.com",
                    role="Admin",
                )
                admin.set_password("adminpass123")
                db.session.add(admin)
                db.session.commit()
                logger.info("[Database Setup] Seeded default administrator account.")
        except Exception as e:
            db.session.rollback()
            logger.error("[Database Setup] Failed to seed admin user: %s", e)

    return app

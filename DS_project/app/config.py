import os


def load_dotenv():
    """Custom lightweight helper to load variables from .env file into environment."""
    base_dir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    dotenv_path = os.path.join(base_dir, ".env")
    if os.path.exists(dotenv_path):
        with open(dotenv_path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#") and "=" in line:
                    key, val = line.split("=", 1)
                    val = val.strip().strip('"').strip("'")
                    # Only set if not already in environment (allows real env vars to take precedence)
                    if key.strip() not in os.environ:
                        os.environ[key.strip()] = val


# Load env variables prior to defining Config class attributes
load_dotenv()


class Config:
    # Flask settings
    SECRET_KEY = os.environ.get("SECRET_KEY", "dev_key_for_legal_doc_generator_12345")

    # Database Settings: Default to configured MySQL in .env, fallback to SQLite for local safety
    BASE_DIR = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'legal_doc_gen.db')}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # Paths
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "app", "static", "uploads")
    MODEL_DIR = os.path.join(BASE_DIR, "app", "services", "models")
    TEMPLATE_DIR = os.path.join(BASE_DIR, "data", "templates")

    # AI Config
    GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY", "")
    OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")

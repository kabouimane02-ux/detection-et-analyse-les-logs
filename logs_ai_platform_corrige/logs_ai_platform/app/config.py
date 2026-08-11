import os
from dotenv import load_dotenv

load_dotenv()

basedir = os.path.abspath(os.path.dirname(os.path.dirname(__file__)))


class Config:
    """Configuration de l'application (cf. cahier des charges - section Technologies / MySQL)."""

    SECRET_KEY = os.environ.get("SECRET_KEY", "change-moi-en-production")

    MYSQL_HOST = os.environ.get("MYSQL_HOST", "localhost")
    MYSQL_PORT = os.environ.get("MYSQL_PORT", "3306")
    MYSQL_USER = os.environ.get("MYSQL_USER", "logsuser")
    MYSQL_PASSWORD = os.environ.get("MYSQL_PASSWORD", "logspassword")
    MYSQL_DATABASE = os.environ.get("MYSQL_DATABASE", "logs_ai_db")

    # Bascule automatique sur SQLite si aucune base MySQL n'est joignable
    # (utile pour développement local rapide sans Docker).
    USE_SQLITE = os.environ.get("USE_SQLITE", "0") == "1"

    # Intégration optionnelle Ollama pour l'analyse IA.
    USE_OLLAMA = os.environ.get("USE_OLLAMA", "0") == "1"
    OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "llama2")
    OLLAMA_TIMEOUT = int(os.environ.get("OLLAMA_TIMEOUT", "30"))
    OLLAMA_PATH = os.environ.get("OLLAMA_PATH")

    if USE_SQLITE:
        SQLALCHEMY_DATABASE_URI = "sqlite:///" + os.path.join(basedir, "instance", "logs_ai_dev.db")
    else:
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DATABASE}"
        )

    SQLALCHEMY_TRACK_MODIFICATIONS = False

    UPLOAD_FOLDER = os.path.join(basedir, "uploads")
    ALLOWED_EXTENSIONS = {"txt", "log", "csv", "json"}
    MAX_CONTENT_LENGTH = 20 * 1024 * 1024  # 20 Mo

    # Seuil par défaut du détecteur d'anomalies (modifiable par l'administrateur)
    ANOMALY_CONTAMINATION = float(os.environ.get("ANOMALY_CONTAMINATION", "0.1"))

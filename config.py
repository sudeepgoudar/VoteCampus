"""Environment-based PostgreSQL configuration for VoteCampus."""

import os
from dotenv import load_dotenv

load_dotenv()

DB_CONFIG = {
    "host": os.getenv("DB_HOST"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "dbname": os.getenv("DB_NAME", "postgres"),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD"),
    "sslmode": os.getenv("DB_SSLMODE", "require"),
}


def validate_db_config():
    """Fail with a clear message when required database settings are absent."""
    required = ("host", "user", "password")
    missing = [key for key in required if not DB_CONFIG.get(key)]
    if missing:
        names = ", ".join(missing)
        raise RuntimeError(
            f"Missing PostgreSQL settings: {names}. "
            "Copy .env.example to .env and configure your database."
        )

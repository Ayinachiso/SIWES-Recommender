from dotenv import load_dotenv
import os
from typing import Optional

load_dotenv()


def _get_env(name: str, default: Optional[str] = None) -> Optional[str]:
    value = os.getenv(name)
    if value is None:
        return default
    value = value.strip()
    if value == "":
        return default
    return value


def _get_int_env(name: str, default: int) -> int:
    raw = _get_env(name)
    if raw is None:
        return default
    try:
        return int(raw)
    except ValueError:
        return default


DATABASE_URL = _get_env("DATABASE_URL")
if DATABASE_URL is None:
    raise RuntimeError("DATABASE_URL is required in environment variables")

# Some hosts (Render, Heroku, older Neon URLs) hand out "postgres://..."
# but SQLAlchemy with psycopg2 expects "postgresql://...". We swap the
# prefix here so the same code runs locally and in production.
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = "postgresql://" + DATABASE_URL[len("postgres://"):]

# Use a strong value in .env for thesis/demo deployment.
JWT_SECRET_KEY = _get_env("JWT_SECRET_KEY", "change-this-dev-secret")
JWT_ALGORITHM = _get_env("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = _get_int_env("ACCESS_TOKEN_EXPIRE_MINUTES", 120)
RECOMMENDATION_MODEL_PATH = _get_env(
    "RECOMMENDATION_MODEL_PATH",
    "app/ml/recommendation_random_forest.pkl",
)
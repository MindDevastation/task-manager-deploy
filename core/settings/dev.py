"""Local development only; production uses the explicit prod module."""
from .base import *
from django.core.management.utils import get_random_secret_key

SECRET_KEY = os.getenv("SECRET_KEY") or get_random_secret_key()
DEBUG = os.getenv("DEBUG", "false").lower() == "true"
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]")

# The dev path deliberately cannot fall through to an external database.
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": os.getenv("DB_SQLITE_PATH", BASE_DIR / "db.sqlite3"),
    }
}

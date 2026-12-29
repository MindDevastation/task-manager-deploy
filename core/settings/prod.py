"""Production PostgreSQL configuration; fail closed without valid environment."""
from .base import *
from django.core.exceptions import ImproperlyConfigured


def required_env(name):
    value = os.getenv(name, "")
    if not value.strip() or (value.strip().startswith("<") and value.strip().endswith(">")):
        raise ImproperlyConfigured(f"Production requires {name}")
    return value


SECRET_KEY = required_env("SECRET_KEY")
if len(SECRET_KEY) < 50 or len(set(SECRET_KEY)) < 5 or SECRET_KEY.startswith("django-insecure-"):
    raise ImproperlyConfigured("Production requires a strong SECRET_KEY")
DEBUG = False
ALLOWED_HOSTS = env_list("ALLOWED_HOSTS")
RENDER_EXTERNAL_HOSTNAME = os.getenv("RENDER_EXTERNAL_HOSTNAME")
if RENDER_EXTERNAL_HOSTNAME:
    ALLOWED_HOSTS.append(RENDER_EXTERNAL_HOSTNAME)
if not ALLOWED_HOSTS or any("*" in host for host in ALLOWED_HOSTS):
    raise ImproperlyConfigured("Production requires explicit ALLOWED_HOSTS")

SECURE_SSL_REDIRECT = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
SECURE_HSTS_SECONDS = 31536000
# Only enable when a trusted proxy strips and rewrites X-Forwarded-Proto.
if os.getenv("TRUST_PROXY_SSL_HEADER", "false").lower() == "true":
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

try:
    database_port = int(required_env("POSTGRES_DB_PORT"))
except ValueError as exc:
    raise ImproperlyConfigured("POSTGRES_DB_PORT must be an integer") from exc
if not 1 <= database_port <= 65535:
    raise ImproperlyConfigured("POSTGRES_DB_PORT must be between 1 and 65535")

# Certificate and server hostname validation is mandatory. Do not silently
# downgrade encrypted production connections to unverified or plaintext.
DB_OPTIONS = {"sslmode": "verify-full"}
if os.getenv("POSTGRES_SSLROOTCERT"):
    DB_OPTIONS["sslrootcert"] = os.environ["POSTGRES_SSLROOTCERT"]

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": required_env("POSTGRES_DB"),
        "USER": required_env("POSTGRES_USER"),
        "PASSWORD": required_env("POSTGRES_PASSWORD"),
        "HOST": required_env("POSTGRES_HOST"),
        "PORT": database_port,
        "OPTIONS": DB_OPTIONS,
    }
}

# Avoid printing password-reset tokens to production process logs. A real
# mail backend must be configured and tested separately before launch.
EMAIL_BACKEND = os.getenv("EMAIL_BACKEND", "django.core.mail.backends.dummy.EmailBackend")

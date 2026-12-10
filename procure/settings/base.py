"""Settings shared by every environment. Environment specifics live in test.py and prod.py.

Select one with DJANGO_SETTINGS_MODULE (procure.settings.base for local dev).
"""

import os
from pathlib import Path
from urllib.parse import unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent.parent.parent


def env(name: str, default: str | None = None) -> str:
    value = os.environ.get(name, default)
    if value is None:
        raise RuntimeError(f"Missing required environment variable {name}")
    return value


def env_bool(name: str, default: bool = False) -> bool:
    return env(name, "1" if default else "0").lower() in {"1", "true", "yes", "on"}


def database_from_url(url: str) -> dict:
    parts = urlparse(url)
    if parts.scheme not in {"postgres", "postgresql"}:
        raise RuntimeError(f"Unsupported DATABASE_URL scheme {parts.scheme!r}")
    return {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": parts.path.lstrip("/"),
        "USER": unquote(parts.username or ""),
        "PASSWORD": unquote(parts.password or ""),
        "HOST": parts.hostname or "",
        "PORT": str(parts.port or 5432),
        # PgBouncer runs in transaction mode in front of RDS (D14): no server-side cursors,
        # no persistent connections held per worker.
        "CONN_MAX_AGE": int(env("DB_CONN_MAX_AGE", "0")),
        "DISABLE_SERVER_SIDE_CURSORS": env_bool("DB_BEHIND_PGBOUNCER", False),
        "ATOMIC_REQUESTS": False,
    }


SECRET_KEY = env("DJANGO_SECRET_KEY", "dev-only-not-secret")
DEBUG = env_bool("DJANGO_DEBUG", False)
ALLOWED_HOSTS = [h for h in env("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h]

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.staticfiles",
    "rest_framework",
    "strawberry_django",
    "mozilla_django_oidc",
    "org",
    "vendors",
    "purchasing",
    "inventory",
    "integrations",
    "audit",
    "api_tokens",
    "reporting",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "procure.urls"
WSGI_APPLICATION = "procure.wsgi.application"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "APP_DIRS": True,
        "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
    }
]

DATABASES = {"default": database_from_url(env("DATABASE_URL", "postgres://procure:procure@localhost:55432/procure"))}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_USER_MODEL = "org.User"

# D6: people sign in through the company IdP over OIDC, then use an HttpOnly session cookie.
AUTHENTICATION_BACKENDS = [
    "org.auth.ProcureOIDCBackend",
    "django.contrib.auth.backends.ModelBackend",
]
OIDC_RP_CLIENT_ID = env("OIDC_RP_CLIENT_ID", "procure")
OIDC_RP_CLIENT_SECRET = env("OIDC_RP_CLIENT_SECRET", "")
OIDC_RP_SIGN_ALGO = "RS256"
OIDC_OP_AUTHORIZATION_ENDPOINT = env("OIDC_OP_AUTHORIZATION_ENDPOINT", "https://idp.example.com/authorize")
OIDC_OP_TOKEN_ENDPOINT = env("OIDC_OP_TOKEN_ENDPOINT", "https://idp.example.com/token")
OIDC_OP_USER_ENDPOINT = env("OIDC_OP_USER_ENDPOINT", "https://idp.example.com/userinfo")
OIDC_OP_JWKS_ENDPOINT = env("OIDC_OP_JWKS_ENDPOINT", "https://idp.example.com/jwks")
OIDC_RP_SCOPES = "openid email profile groups"
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "api_tokens.authentication.ApiTokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.IsAuthenticated"],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "COERCE_DECIMAL_TO_STRING": True,
}

REDIS_URL = env("REDIS_URL", "redis://localhost:56379/0")
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.redis.RedisCache",
        "LOCATION": REDIS_URL,
        "KEY_PREFIX": "procure",
    }
}

CELERY_BROKER_URL = env("CELERY_BROKER_URL", REDIS_URL)
CELERY_TASK_ACKS_LATE = True
CELERY_WORKER_PREFETCH_MULTIPLIER = 1
CELERY_BEAT_SCHEDULE = {
    "relay-outbox": {"task": "integrations.tasks.relay_outbox", "schedule": 10.0},
    "reconcile-vendors": {"task": "integrations.tasks.reconcile_vendors", "schedule": 24 * 60 * 60.0},
}

# Accounting integration (D8). The client is swappable: a fake for dev and tests, HTTP in prod.
ACCOUNTING_CLIENT = env("ACCOUNTING_CLIENT", "integrations.accounting.FakeAccountingClient")
ACCOUNTING_BASE_URL = env("ACCOUNTING_BASE_URL", "https://accounting.example.com/api")
ACCOUNTING_API_KEY = env("ACCOUNTING_API_KEY", "")
ACCOUNTING_WEBHOOK_SECRET = env("ACCOUNTING_WEBHOOK_SECRET", "dev-webhook-secret").encode()

# Business rules that are configuration, not code.
APPROVAL_FINANCE_THRESHOLD = env("APPROVAL_FINANCE_THRESHOLD", "10000.00")

# GraphQL limits (D3, B9).
GRAPHQL_MAX_DEPTH = 6
GRAPHQL_MAX_COST = 500
GRAPHQL_GRAPHIQL = DEBUG

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = False
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
}

"""Production settings. Every secret comes from the environment (ECS task definition / Secrets Manager)."""

from .base import *  # noqa: F403
from .base import env

DEBUG = False
SECRET_KEY = env("DJANGO_SECRET_KEY")
ACCOUNTING_CLIENT = env("ACCOUNTING_CLIENT", "integrations.accounting.HttpAccountingClient")
ACCOUNTING_API_KEY = env("ACCOUNTING_API_KEY")
ACCOUNTING_WEBHOOK_SECRET = env("ACCOUNTING_WEBHOOK_SECRET").encode()
OIDC_RP_CLIENT_SECRET = env("OIDC_RP_CLIENT_SECRET")

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True
SECURE_HSTS_SECONDS = 60 * 60 * 24 * 365
SECURE_HSTS_INCLUDE_SUBDOMAINS = True
SECURE_CONTENT_TYPE_NOSNIFF = True
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True
GRAPHQL_GRAPHIQL = False

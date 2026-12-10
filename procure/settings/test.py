"""Test settings: real PostgreSQL (docker compose `postgres` on :55432 locally, a service container in CI),
in-process cache and eager Celery so tests need no running worker."""

from .base import *  # noqa: F403

DEBUG = False
SECRET_KEY = "test-not-secret"  # noqa: S105
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

CACHES = {"default": {"BACKEND": "django.core.cache.backends.locmem.LocMemCache"}}

CELERY_TASK_ALWAYS_EAGER = True
CELERY_TASK_EAGER_PROPAGATES = True

ACCOUNTING_CLIENT = "integrations.accounting.FakeAccountingClient"
ACCOUNTING_WEBHOOK_SECRET = b"test-webhook-secret"

# The public demo app (procure.settings.demo) is installed so its tests run; its URLs are not mounted.
INSTALLED_APPS = [*INSTALLED_APPS, "demo"]  # noqa: F405

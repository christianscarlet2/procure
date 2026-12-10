"""The accounting system for the public demo: the fake client, plus an outage switch visitors control.

The switch lives in the shared cache so the web process can flip it and the Celery relay sees it.
"""

from __future__ import annotations

from typing import Any

from django.core.cache import cache

from integrations.accounting import FakeAccountingClient, TransientError

OUTAGE_KEY = "demo:accounting-down"


def is_down() -> bool:
    return bool(cache.get(OUTAGE_KEY))


def set_down(down: bool) -> None:
    if down:
        cache.set(OUTAGE_KEY, 1, timeout=15 * 60)  # an abandoned outage heals itself
    else:
        cache.delete(OUTAGE_KEY)


class DemoAccountingClient(FakeAccountingClient):
    def post_purchase_order(self, payload: dict[str, Any], *, idempotency_key: str) -> str:
        if is_down():
            raise TransientError("503 from accounting (demo outage switched on)")
        return super().post_purchase_order(payload, idempotency_key=idempotency_key)

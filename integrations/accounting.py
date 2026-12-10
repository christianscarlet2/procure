"""Accounting system client (D8).

`AccountingClient` is the interface. `FakeAccountingClient` is used in dev and tests and behaves
like the real API where it matters: it deduplicates on the idempotency key. `HttpAccountingClient`
is a minimal stdlib implementation for the real provider.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from typing import Any, Protocol

from django.conf import settings
from django.utils.module_loading import import_string


class AccountingError(Exception):
    """Permanent rejection (validation error, unknown vendor). Retrying will not help."""


class TransientError(AccountingError):
    """Timeouts, 5xx, connection resets. Retry with backoff."""


class RateLimited(TransientError):
    def __init__(self, retry_after: int):
        super().__init__(f"rate limited, retry after {retry_after}s")
        self.retry_after = retry_after


class AccountingClient(Protocol):
    def post_purchase_order(self, payload: dict[str, Any], *, idempotency_key: str) -> str: ...

    def list_vendors(self) -> list[dict[str, Any]]: ...


class FakeAccountingClient:
    def __init__(self, vendors: list[dict[str, Any]] | None = None):
        self.posted: dict[str, dict[str, Any]] = {}
        self.calls: list[str] = []
        self.failures: list[Exception] = []  # raised in order, one per call, before succeeding
        self.vendors = vendors or []

    def post_purchase_order(self, payload: dict[str, Any], *, idempotency_key: str) -> str:
        self.calls.append(idempotency_key)
        if self.failures:
            raise self.failures.pop(0)
        self.posted.setdefault(idempotency_key, payload)  # same key twice = one remote record
        return f"acct-{idempotency_key}"

    def list_vendors(self) -> list[dict[str, Any]]:
        return list(self.vendors)


class HttpAccountingClient:
    timeout = 10

    def __init__(self, base_url: str | None = None, api_key: str | None = None):
        self.base_url = (base_url or settings.ACCOUNTING_BASE_URL).rstrip("/")
        self.api_key = api_key or settings.ACCOUNTING_API_KEY

    def _request(self, method: str, path: str, body: dict | None = None, headers: dict | None = None):
        req = urllib.request.Request(  # noqa: S310 - base URL is configuration, always https
            f"{self.base_url}{path}", method=method,
            data=json.dumps(body).encode() if body is not None else None,
            headers={"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json",
                     **(headers or {})},
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # noqa: S310
                return json.loads(resp.read() or b"null")
        except urllib.error.HTTPError as exc:
            if exc.code == 429:
                raise RateLimited(int(exc.headers.get("Retry-After", "30"))) from exc
            if exc.code >= 500:
                raise TransientError(f"{exc.code} from accounting") from exc
            raise AccountingError(f"{exc.code}: {exc.read()[:500]!r}") from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            raise TransientError(str(exc)) from exc

    def post_purchase_order(self, payload: dict[str, Any], *, idempotency_key: str) -> str:
        data = self._request("POST", "/purchase-orders", payload, {"Idempotency-Key": idempotency_key})
        return str(data["id"])

    def list_vendors(self) -> list[dict[str, Any]]:
        return self._request("GET", "/vendors")["results"]


_override: AccountingClient | None = None  # tests install a fake instance here


def get_client() -> AccountingClient:
    return _override or import_string(settings.ACCOUNTING_CLIENT)()


def post_purchase_order(payload: dict[str, Any], *, idempotency_key: str) -> str:
    return get_client().post_purchase_order(payload, idempotency_key=idempotency_key)


def list_vendors() -> list[dict[str, Any]]:
    return get_client().list_vendors()

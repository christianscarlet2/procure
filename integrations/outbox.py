"""Public interface for writing outbox events. Callers never import integrations.models."""

from typing import Any

from django.db import transaction

from .models import OutboxEvent


class NotInTransaction(RuntimeError):
    pass


def publish(*, topic: str, key: str, payload: dict[str, Any]) -> OutboxEvent:
    """Write an outbox row. Refuses to run outside a transaction: the whole point is that the
    event commits or rolls back together with the state change that caused it."""
    if not transaction.get_connection().in_atomic_block:
        raise NotInTransaction("outbox.publish must be called inside transaction.atomic")
    return OutboxEvent.objects.create(topic=topic, key=key, payload=payload)

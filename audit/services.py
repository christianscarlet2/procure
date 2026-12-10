from __future__ import annotations

from typing import Any

from django.db import models

from .models import AuditLog


def record(actor, obj: models.Model, action: str, *, before: dict[str, Any] | None = None,
           after: dict[str, Any] | None = None) -> AuditLog:
    return AuditLog.objects.create(
        actor=actor if getattr(actor, "pk", None) else None,
        action=action,
        object_type=obj._meta.label,
        object_id=str(obj.pk),
        before=before,
        after=after,
    )


def history(obj: models.Model):
    return AuditLog.objects.filter(object_type=obj._meta.label, object_id=str(obj.pk)).order_by("at", "id")

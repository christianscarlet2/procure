"""Public interface of the org app. Other apps call these; they never import org.models."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING

from django.db.models import F
from django.utils import timezone

from .models import Budget

if TYPE_CHECKING:
    from .models import User


class NoBudget(Exception):
    def __init__(self, department_id: int, period: str):
        super().__init__(f"No budget for department {department_id} in {period}")
        self.department_id = department_id
        self.period = period


def current_period(today: date | None = None) -> str:
    today = today or timezone.localdate()
    return f"{today.year}-Q{(today.month - 1) // 3 + 1}"


def lock_budget(department_id: int, period: str) -> Budget:
    """Return the budget row locked FOR UPDATE. Must be called inside transaction.atomic."""
    try:
        return Budget.objects.select_for_update().get(department_id=department_id, period=period)
    except Budget.DoesNotExist:
        raise NoBudget(department_id, period) from None


def release(department_id: int, period: str, amount: Decimal) -> None:
    Budget.objects.filter(department_id=department_id, period=period).update(committed=F("committed") - amount)


def managed_department_ids(user: User) -> set[int]:
    return set(user.managed_departments.values_list("pk", flat=True))

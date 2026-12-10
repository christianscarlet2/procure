"""Who may do what to a purchase order. Amount thresholds are configuration (QA: approvals by amount)."""

from __future__ import annotations

from decimal import Decimal
from typing import TYPE_CHECKING

from django.conf import settings

from org import services as org

if TYPE_CHECKING:
    from org.models import User

    from .models import PurchaseOrder


class NotAllowed(Exception):
    pass


def finance_threshold() -> Decimal:
    return Decimal(settings.APPROVAL_FINANCE_THRESHOLD)


def require_can_request(user: User, department_id: int) -> None:
    if user.is_finance or user.department_id == department_id \
            or department_id in org.managed_department_ids(user):
        return
    raise NotAllowed("You can only raise purchase orders for your own department.")


def require_can_approve(approver: User, po: PurchaseOrder) -> None:
    if po.requested_by_id == approver.pk:
        raise NotAllowed("You cannot approve your own purchase order.")
    if approver.is_finance:
        return
    if po.department_id not in org.managed_department_ids(approver):
        raise NotAllowed("Only the department's manager or finance can approve.")
    if po.total > finance_threshold():
        raise NotAllowed(f"Finance approval is required above {finance_threshold()}.")

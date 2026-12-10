"""Purchase order state transitions (D5).

One function per transition. Each takes the PO row lock first, checks the transition table, and
writes the status change, its side records (approval, budget, outbox event, audit) in one
transaction. No signals: every side effect is visible here.
"""

from __future__ import annotations

from collections.abc import Iterable
from decimal import Decimal
from typing import TYPE_CHECKING, Any

from django.db import IntegrityError, transaction
from django.db.models import F
from django.utils import timezone

from audit import services as audit
from integrations import outbox
from org import services as budgets
from org.services import current_period

from . import policy
from .events import PurchaseOrderEventSchema
from .models import Approval, POLine, PurchaseOrder

if TYPE_CHECKING:
    from org.models import User

Status = PurchaseOrder.Status

ALLOWED = {
    Status.DRAFT: {Status.SUBMITTED, Status.CANCELLED},
    Status.SUBMITTED: {Status.APPROVED, Status.REJECTED, Status.CANCELLED},
    Status.APPROVED: {Status.SENT, Status.CANCELLED},
    Status.SENT: {Status.RECEIVED},
    Status.RECEIVED: {Status.CLOSED},
}


class InvalidTransition(Exception):
    def __init__(self, from_status: str, to_status: str):
        super().__init__(f"Cannot move a purchase order from {from_status} to {to_status}")
        self.from_status = str(from_status)
        self.to_status = str(to_status)


class OverBudget(Exception):
    def __init__(self, remaining: Decimal, total: Decimal):
        super().__init__(f"Order total {total} exceeds remaining budget {remaining}")
        self.remaining = remaining
        self.total = total


class EmptyOrder(Exception):
    pass


class OverReceipt(Exception):
    pass


class AlreadyRevised(Exception):
    pass


def _check(po: PurchaseOrder, to: str) -> None:
    if to not in ALLOWED.get(po.status, set()):
        raise InvalidTransition(po.status, to)


def _lock(po_id: int, user: User) -> PurchaseOrder:
    return PurchaseOrder.objects.visible_to(user).select_for_update().get(pk=po_id)


def _money(value: Any) -> Decimal:
    return Decimal(value).quantize(Decimal("0.01"))


@transaction.atomic
def create_draft(user: User, *, department_id: int, vendor_id: int, currency: str,
                 lines: Iterable[dict[str, Any]]) -> PurchaseOrder:
    policy.require_can_request(user, department_id)
    po = PurchaseOrder.objects.create(department_id=department_id, vendor_id=vendor_id,
                                      requested_by=user, currency=currency)
    objs = [POLine(po=po, sku=ln["sku"], description=ln.get("description", ""),
                   quantity=ln["quantity"], unit_price=_money(ln["unit_price"])) for ln in lines]
    if not objs:
        raise EmptyOrder("A purchase order needs at least one line.")
    POLine.objects.bulk_create(objs)
    po.total = sum((o.line_total for o in objs), Decimal("0.00"))
    po.save(update_fields=["total"])
    audit.record(user, po, "created", after={"total": str(po.total), "lines": len(objs)})
    return po


@transaction.atomic
def submit(po_id: int, user: User) -> PurchaseOrder:
    po = _lock(po_id, user)
    _check(po, Status.SUBMITTED)
    po.status = Status.SUBMITTED
    po.save(update_fields=["status"])
    audit.record(user, po, "submitted", before={"status": Status.DRAFT}, after={"status": po.status})
    return po


@transaction.atomic
def approve(po_id: int, approver: User) -> PurchaseOrder:
    po = (PurchaseOrder.objects.visible_to(approver)
          .select_for_update().get(pk=po_id))          # row lock: concurrent clicks queue here
    if Status.APPROVED not in ALLOWED.get(po.status, set()):
        raise InvalidTransition(po.status, Status.APPROVED)
    policy.require_can_approve(approver, po)            # amount thresholds, role
    budget = budgets.lock_budget(po.department_id, current_period())   # FOR UPDATE, inside the lock
    if budget.remaining < po.total and not approver.is_finance:
        raise OverBudget(budget.remaining, po.total)

    budget.committed = F("committed") + po.total
    budget.save(update_fields=["committed"])
    Approval.objects.create(po=po, approver=approver)
    po.status = Status.APPROVED
    po.save(update_fields=["status"])
    outbox.publish(topic="po.approved", key=str(po.pk),
                   payload=PurchaseOrderEventSchema.dump(po))   # same transaction
    audit.record(approver, po, "approved", before={"status": Status.SUBMITTED}, after={"status": po.status})
    return po


@transaction.atomic
def reject(po_id: int, approver: User, reason: str = "") -> PurchaseOrder:
    po = _lock(po_id, approver)
    _check(po, Status.REJECTED)
    policy.require_can_approve(approver, po)
    po.status = Status.REJECTED
    po.save(update_fields=["status"])
    audit.record(approver, po, "rejected", before={"status": Status.SUBMITTED},
                 after={"status": po.status, "reason": reason})
    return po


@transaction.atomic
def mark_sent(po_id: int, user: User) -> PurchaseOrder:
    po = _lock(po_id, user)
    _check(po, Status.SENT)
    po.status = Status.SENT
    po.save(update_fields=["status"])
    audit.record(user, po, "sent", before={"status": Status.APPROVED}, after={"status": po.status})
    return po


@transaction.atomic
def cancel(po_id: int, user: User) -> PurchaseOrder:
    """Cancelled is a business state, not a deletion (D4). An approved PO gives its budget back."""
    po = _lock(po_id, user)
    _check(po, Status.CANCELLED)
    was = po.status
    if was == Status.APPROVED:
        approved_at = po.approvals.order_by("-at").values_list("at", flat=True).first()
        budgets.release(po.department_id, current_period(timezone.localtime(approved_at).date()), po.total)
    po.status = Status.CANCELLED
    po.save(update_fields=["status"])
    if was == Status.APPROVED:
        outbox.publish(topic="po.cancelled", key=str(po.pk), payload=PurchaseOrderEventSchema.dump(po))
    audit.record(user, po, "cancelled", before={"status": was}, after={"status": po.status})
    return po


@transaction.atomic
def revise(po_id: int, user: User) -> PurchaseOrder:
    """Approved POs are immutable; a change is a new draft revision that goes back through approval."""
    po = _lock(po_id, user)
    if po.status not in {Status.APPROVED, Status.SENT}:
        raise InvalidTransition(po.status, "revised")
    try:
        with transaction.atomic():
            draft = PurchaseOrder.objects.create(department_id=po.department_id, vendor_id=po.vendor_id,
                                                 requested_by=user, currency=po.currency, total=po.total,
                                                 revision_of=po)
    except IntegrityError:
        raise AlreadyRevised(f"PO {po.pk} already has a revision") from None
    POLine.objects.bulk_create([POLine(po=draft, sku=ln.sku, description=ln.description, quantity=ln.quantity,
                                       unit_price=ln.unit_price) for ln in po.lines.all()])
    audit.record(user, draft, "revision_created", after={"revision_of": po.pk})
    return draft


@transaction.atomic
def record_receipt(po_id: int, line_id: int, quantity: int, user: User) -> POLine:
    """Count goods in against a line. Called by inventory.services.receive."""
    po = _lock(po_id, user)
    if po.status != Status.SENT:
        raise InvalidTransition(po.status, Status.RECEIVED)
    try:
        with transaction.atomic():
            updated = (POLine.objects.filter(pk=line_id, po=po)
                       .update(received_quantity=F("received_quantity") + quantity))
    except IntegrityError:
        raise OverReceipt(f"Receiving {quantity} would exceed the ordered quantity") from None
    if not updated:
        raise POLine.DoesNotExist(line_id)
    if not po.lines.filter(received_quantity__lt=F("quantity")).exists():
        po.status = Status.RECEIVED
        po.save(update_fields=["status"])
        audit.record(user, po, "received", before={"status": Status.SENT}, after={"status": po.status})
    return POLine.objects.get(pk=line_id)

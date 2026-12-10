from decimal import Decimal
from unittest import mock

import pytest
from django.db import IntegrityError, transaction

from audit.services import history
from integrations import outbox
from integrations.models import OutboxEvent
from org.models import Budget
from org.services import NoBudget
from purchasing import services
from purchasing.models import Approval, PurchaseOrder
from purchasing.policy import NotAllowed

from .factories import BudgetFactory, PurchaseOrderFactory, VendorFactory

pytestmark = pytest.mark.django_db
Status = PurchaseOrder.Status


def test_transition_table_matches_the_lifecycle():
    assert services.ALLOWED[Status.SUBMITTED] == {Status.APPROVED, Status.REJECTED, Status.CANCELLED}
    assert services.ALLOWED[Status.APPROVED] == {Status.SENT, Status.CANCELLED}
    for terminal in (Status.REJECTED, Status.CLOSED, Status.CANCELLED):
        assert terminal not in services.ALLOWED


def test_approve_writes_approval_budget_outbox_and_audit_together(submitted_po, manager, budget):
    po = services.approve(submitted_po.pk, manager)

    assert po.status == Status.APPROVED
    assert Approval.objects.filter(po=po, approver=manager).count() == 1
    budget.refresh_from_db()
    assert budget.committed == Decimal("753.00")
    event = OutboxEvent.objects.get(topic="po.approved", key=str(po.pk))
    assert event.payload["total"] == "753.00"
    assert len(event.payload["lines"]) == 3
    assert [a.action for a in history(po)] == ["approved"]


def test_cannot_approve_a_draft(department, requester, manager, budget):
    po = PurchaseOrderFactory(department=department, requested_by=requester, lines=1)
    with pytest.raises(services.InvalidTransition) as exc:
        services.approve(po.pk, manager)
    assert exc.value.from_status == "draft"


def test_cannot_approve_twice_or_after_reject(submitted_po, manager):
    services.reject(submitted_po.pk, manager, "wrong vendor")
    with pytest.raises(services.InvalidTransition):
        services.approve(submitted_po.pk, manager)
    with pytest.raises(services.InvalidTransition):
        services.reject(submitted_po.pk, manager)


def test_full_happy_path(department, requester, manager, budget, finance):
    po = services.create_draft(requester, department_id=department.pk, vendor_id=VendorFactory().pk,
                               currency="USD", lines=[{"sku": "A", "quantity": 3, "unit_price": "19.99"}])
    assert po.total == Decimal("59.97")
    services.submit(po.pk, requester)
    services.approve(po.pk, manager)
    services.mark_sent(po.pk, finance)
    assert PurchaseOrder.objects.get(pk=po.pk).status == Status.SENT


def test_over_budget_blocks_a_manager_and_changes_nothing(department, requester, manager):
    budget = BudgetFactory(department=department, amount=Decimal("700.00"))
    po = PurchaseOrderFactory(department=department, requested_by=requester, status="submitted", lines=3)
    with pytest.raises(services.OverBudget) as exc:
        services.approve(po.pk, manager)
    assert exc.value.remaining == Decimal("700.00")
    po.refresh_from_db()
    budget.refresh_from_db()
    assert po.status == Status.SUBMITTED
    assert budget.committed == 0
    assert not Approval.objects.exists()
    assert not OutboxEvent.objects.exists()


def test_finance_can_override_budget(department, requester, finance):
    BudgetFactory(department=department, amount=Decimal("100.00"))
    po = PurchaseOrderFactory(department=department, requested_by=requester, status="submitted", lines=3)
    assert services.approve(po.pk, finance).status == Status.APPROVED
    assert Budget.objects.get(department=department).committed == Decimal("753.00")


def test_missing_budget_is_an_error(department, requester, manager):
    po = PurchaseOrderFactory(department=department, requested_by=requester, status="submitted", lines=1)
    with pytest.raises(NoBudget):
        services.approve(po.pk, manager)


def test_manager_cannot_approve_above_finance_threshold(department, requester, manager, budget, finance):
    po = PurchaseOrderFactory(department=department, requested_by=requester, status="submitted",
                              lines=1, lines__quantity=100, lines__unit_price=Decimal("150.00"))
    assert po.total == Decimal("15000.00")
    with pytest.raises(NotAllowed):
        services.approve(po.pk, manager)
    assert services.approve(po.pk, finance).status == Status.APPROVED


def test_no_self_approval(department, manager, budget):
    po = PurchaseOrderFactory(department=department, requested_by=manager, status="submitted", lines=1)
    with pytest.raises(NotAllowed):
        services.approve(po.pk, manager)


def test_requester_cannot_even_see_the_po_to_approve_it(submitted_po, department):
    from .factories import UserFactory

    other = UserFactory(department=department)
    with pytest.raises(PurchaseOrder.DoesNotExist):
        services.approve(submitted_po.pk, other)


def test_outbox_rolls_back_with_the_transition(submitted_po, manager, budget):
    with mock.patch("purchasing.services.audit.record", side_effect=RuntimeError("audit down")), \
            pytest.raises(RuntimeError):
        services.approve(submitted_po.pk, manager)
    submitted_po.refresh_from_db()
    budget.refresh_from_db()
    assert submitted_po.status == Status.SUBMITTED
    assert budget.committed == 0
    assert not OutboxEvent.objects.exists()


def test_cancel_approved_releases_budget(submitted_po, manager, budget):
    services.approve(submitted_po.pk, manager)
    services.cancel(submitted_po.pk, manager)
    budget.refresh_from_db()
    assert budget.committed == 0
    assert OutboxEvent.objects.filter(topic="po.cancelled").count() == 1


def test_one_revision_per_approved_po(submitted_po, manager):
    services.approve(submitted_po.pk, manager)
    draft = services.revise(submitted_po.pk, manager)
    assert draft.status == Status.DRAFT
    assert draft.revision_of_id == submitted_po.pk
    assert draft.lines.count() == 3
    with pytest.raises(services.AlreadyRevised):
        services.revise(submitted_po.pk, manager)


@pytest.mark.parametrize("field,value", [("status", "deleted"), ("total", Decimal("-1.00"))])
def test_database_rejects_invalid_rows(submitted_po, field, value):
    with pytest.raises(IntegrityError), transaction.atomic():
        PurchaseOrder.objects.filter(pk=submitted_po.pk).update(**{field: value})


@pytest.mark.django_db(transaction=True)
def test_outbox_publish_refuses_to_run_outside_a_transaction():
    with pytest.raises(outbox.NotInTransaction):
        outbox.publish(topic="po.approved", key="1", payload={})

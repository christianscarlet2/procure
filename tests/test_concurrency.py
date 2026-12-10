"""Approval races against real PostgreSQL row locks (D5, D11). Each thread has its own connection."""

import threading
from decimal import Decimal

import pytest
from django.db import connection

from integrations.models import OutboxEvent
from org.models import Budget
from org.roles import Role
from purchasing import services
from purchasing.models import Approval

from .factories import BudgetFactory, DepartmentFactory, PurchaseOrderFactory, UserFactory

pytestmark = [pytest.mark.postgres_only, pytest.mark.django_db(transaction=True)]


def run_concurrently(*calls):
    barrier = threading.Barrier(len(calls))
    results: list = [None] * len(calls)

    def worker(i, fn):
        try:
            barrier.wait()
            results[i] = fn()
        except Exception as exc:  # noqa: BLE001 - the test inspects what each thread raised
            results[i] = exc
        finally:
            connection.close()

    threads = [threading.Thread(target=worker, args=(i, fn)) for i, fn in enumerate(calls)]
    for t in threads:
        t.start()
    for t in threads:
        t.join(timeout=30)
    return results


@pytest.fixture
def setup():
    dept = DepartmentFactory()
    manager = UserFactory(role=Role.MANAGER, department=dept)
    dept.manager = manager
    dept.save()
    finance = UserFactory(role=Role.FINANCE)
    requester = UserFactory(department=dept)
    return dept, manager, finance, requester


def test_two_concurrent_approvals_produce_one_approval_and_one_sync(setup):
    dept, manager, finance, requester = setup
    BudgetFactory(department=dept, amount=Decimal("10000.00"))
    po = PurchaseOrderFactory(department=dept, requested_by=requester, status="submitted", lines=3)

    results = run_concurrently(lambda: services.approve(po.pk, manager),
                               lambda: services.approve(po.pk, finance))

    errors = [r for r in results if isinstance(r, Exception)]
    assert len(errors) == 1 and isinstance(errors[0], services.InvalidTransition)
    assert Approval.objects.filter(po=po).count() == 1
    assert OutboxEvent.objects.filter(key=str(po.pk)).count() == 1
    assert Budget.objects.get(department=dept).committed == po.total


def test_budget_is_checked_under_the_lock(setup):
    """Two POs that each fit the budget but not together: only one may be approved."""
    dept, manager, _, requester = setup
    BudgetFactory(department=dept, amount=Decimal("1000.00"))
    po_a = PurchaseOrderFactory(department=dept, requested_by=requester, status="submitted", lines=3)
    po_b = PurchaseOrderFactory(department=dept, requested_by=requester, status="submitted", lines=3)

    results = run_concurrently(lambda: services.approve(po_a.pk, manager),
                               lambda: services.approve(po_b.pk, manager))

    assert sum(isinstance(r, services.OverBudget) for r in results) == 1
    assert Budget.objects.get(department=dept).committed == Decimal("753.00")

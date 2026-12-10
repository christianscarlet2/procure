from decimal import Decimal

import pytest
from django.core.cache import cache
from django.db import connection
from rest_framework.test import APIClient

from integrations import accounting
from org.roles import Role

from .factories import BudgetFactory, DepartmentFactory, PurchaseOrderFactory, UserFactory


def pytest_runtest_setup(item):
    if item.get_closest_marker("postgres_only") and connection.vendor != "postgresql":
        pytest.skip(f"needs PostgreSQL row locks; running on {connection.vendor}")


@pytest.fixture(autouse=True)
def _clear_cache():
    cache.clear()
    yield
    cache.clear()


@pytest.fixture
def fake_accounting(monkeypatch):
    fake = accounting.FakeAccountingClient()
    monkeypatch.setattr(accounting, "_override", fake)
    return fake


@pytest.fixture
def department(db):
    return DepartmentFactory()


@pytest.fixture
def manager(department):
    user = UserFactory(role=Role.MANAGER, department=department)
    department.manager = user
    department.save(update_fields=["manager"])
    return user


@pytest.fixture
def requester(department):
    return UserFactory(role=Role.REQUESTER, department=department)


@pytest.fixture
def finance(db):
    return UserFactory(role=Role.FINANCE)


@pytest.fixture
def budget(department):
    return BudgetFactory(department=department, amount=Decimal("10000.00"))


@pytest.fixture
def submitted_po(department, requester, budget):
    """A submitted PO for 2 x 3 x 125.50 = 753.00 in the manager's department."""
    return PurchaseOrderFactory(department=department, requested_by=requester, status="submitted",
                                lines=3, lines__quantity=2)


@pytest.fixture
def client_for():
    def make(user):
        client = APIClient()
        client.force_login(user)
        return client

    return make


@pytest.fixture
def api_client(manager, client_for):
    """An API client signed in (session cookie, as the dashboard is) as the `manager` fixture."""
    return client_for(manager)

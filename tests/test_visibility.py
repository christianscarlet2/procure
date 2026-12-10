"""visible_to per-role matrix (D7, B2): every read path, every role, exact rows."""

import pytest

from org.roles import Role
from purchasing.models import PurchaseOrder

from .factories import DepartmentFactory, PurchaseOrderFactory, UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def world():
    a, b = DepartmentFactory(name="A"), DepartmentFactory(name="B")
    users = {
        "requester_a": UserFactory(department=a),
        "other_requester_a": UserFactory(department=a),
        "requester_b": UserFactory(department=b),
        "manager_a": UserFactory(role=Role.MANAGER, department=a),
        "manager_b": UserFactory(role=Role.MANAGER, department=b),
        "finance": UserFactory(role=Role.FINANCE, department=None),
        "admin": UserFactory(is_superuser=True, department=None),
    }
    a.manager, b.manager = users["manager_a"], users["manager_b"]
    a.save()
    b.save()
    pos = {
        "a1": PurchaseOrderFactory(department=a, requested_by=users["requester_a"], lines=1),
        "a2": PurchaseOrderFactory(department=a, requested_by=users["other_requester_a"], lines=1),
        "b1": PurchaseOrderFactory(department=b, requested_by=users["requester_b"], lines=1),
    }
    return users, pos


EXPECTED = {
    "requester_a": {"a1"},
    "other_requester_a": {"a2"},
    "requester_b": {"b1"},
    "manager_a": {"a1", "a2"},
    "manager_b": {"b1"},
    "finance": {"a1", "a2", "b1"},
    "admin": {"a1", "a2", "b1"},
}


def ids(pos, names):
    return {pos[n].pk for n in names}


@pytest.mark.parametrize("role", EXPECTED)
def test_queryset(world, role):
    users, pos = world
    assert set(PurchaseOrder.objects.visible_to(users[role]).values_list("pk", flat=True)) == ids(pos, EXPECTED[role])


@pytest.mark.parametrize("role", EXPECTED)
def test_list_endpoint(world, role, client_for):
    users, pos = world
    body = client_for(users[role]).get("/api/v1/purchase-orders/").json()
    assert {row["id"] for row in body["results"]} == ids(pos, EXPECTED[role])


@pytest.mark.parametrize("role", EXPECTED)
def test_detail_endpoint(world, role, client_for):
    users, pos = world
    client = client_for(users[role])
    for name, po in pos.items():
        expected = 200 if name in EXPECTED[role] else 404
        assert client.get(f"/api/v1/purchase-orders/{po.pk}/").status_code == expected, name


@pytest.mark.parametrize("role", EXPECTED)
def test_export_endpoint(world, role, client_for):
    users, pos = world
    rows = client_for(users[role]).get("/api/v1/purchase-orders/export/").content.decode().splitlines()[1:]
    assert {int(r.split(",")[0]) for r in rows} == ids(pos, EXPECTED[role])


@pytest.mark.parametrize("role", EXPECTED)
def test_graphql_purchase_order(world, role, client_for):
    users, pos = world
    client = client_for(users[role])
    seen = set()
    for po in pos.values():
        body = client.post("/graphql/", {"query": f'{{ purchaseOrder(id: "{po.pk}") {{ id }} }}'},
                           format="json").json()
        if body["data"]["purchaseOrder"]:
            seen.add(int(body["data"]["purchaseOrder"]["id"]))
    assert seen == ids(pos, EXPECTED[role])


def test_anonymous_gets_nothing(world, client):
    assert client.get("/api/v1/purchase-orders/").status_code == 401
    assert client.post("/graphql/", {"query": "{ __typename }"}, content_type="application/json").status_code == 401

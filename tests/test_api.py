from decimal import Decimal

import pytest

from integrations.models import OutboxEvent
from purchasing.models import Approval, PurchaseOrder

from .factories import BudgetFactory, PurchaseOrderFactory, VendorFactory

pytestmark = pytest.mark.django_db


def test_approve_returns_the_documented_shape(api_client, submitted_po, manager):
    response = api_client.post(f"/api/v1/purchase-orders/{submitted_po.pk}/approve/")
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == submitted_po.pk
    assert body["status"] == "approved"
    assert body["total"] == "753.00"
    assert body["currency"] == "USD"
    assert body["approvals"][0]["by"] == f"u_{manager.pk}"
    assert body["links"] == {"self": f"/api/v1/purchase-orders/{submitted_po.pk}"}


def test_invalid_transition_is_409(api_client, department, requester, budget):
    po = PurchaseOrderFactory(department=department, requested_by=requester, lines=1)
    response = api_client.post(f"/api/v1/purchase-orders/{po.pk}/approve/")
    assert response.status_code == 409
    assert response.json() == {"error": "invalid_transition", "from": "draft"}


def test_over_budget_is_422(api_client, department, requester):
    BudgetFactory(department=department, amount=Decimal("1200.00"), committed=Decimal("0.00"))
    po = PurchaseOrderFactory(department=department, requested_by=requester, status="submitted",
                              lines=1, lines__quantity=10, lines__unit_price=Decimal("500.00"))
    response = api_client.post(f"/api/v1/purchase-orders/{po.pk}/approve/")
    assert response.status_code == 422
    assert response.json() == {"error": "over_budget", "remaining": "1200.00"}


def test_idempotency_key_replays_instead_of_repeating(api_client, submitted_po):
    url = f"/api/v1/purchase-orders/{submitted_po.pk}/approve/"
    key = f"7f3c1e0a-approve-{submitted_po.pk}"
    first = api_client.post(url, HTTP_IDEMPOTENCY_KEY=key)
    second = api_client.post(url, HTTP_IDEMPOTENCY_KEY=key)
    assert first.status_code == second.status_code == 200
    assert first.json() == second.json()
    assert second["Idempotent-Replayed"] == "true"
    assert Approval.objects.filter(po=submitted_po).count() == 1
    assert OutboxEvent.objects.count() == 1
    # Without the key, a retry is a real second attempt and gets an honest 409.
    assert api_client.post(url).status_code == 409


def test_idempotency_key_reused_for_a_different_request(api_client, submitted_po, department, requester):
    other = PurchaseOrderFactory(department=department, requested_by=requester, status="submitted", lines=1)
    api_client.post(f"/api/v1/purchase-orders/{submitted_po.pk}/approve/", HTTP_IDEMPOTENCY_KEY="k1")
    response = api_client.post(f"/api/v1/purchase-orders/{other.pk}/approve/", HTTP_IDEMPOTENCY_KEY="k1")
    assert response.status_code == 422
    assert PurchaseOrder.objects.get(pk=other.pk).status == "submitted"


def test_create_submit_flow(client_for, requester, department):
    client = client_for(requester)
    vendor = VendorFactory()
    response = client.post("/api/v1/purchase-orders/", {
        "department": department.pk, "vendor": vendor.pk, "currency": "USD",
        "lines": [{"sku": "PAPER-A4", "quantity": 10, "unit_price": "4.25"}],
    }, format="json")
    assert response.status_code == 201, response.json()
    assert response.json()["total"] == "42.50"
    po_id = response.json()["id"]
    assert client.post(f"/api/v1/purchase-orders/{po_id}/submit/").json()["status"] == "submitted"


def test_cannot_raise_a_po_for_another_department(client_for, requester):
    from .factories import DepartmentFactory

    response = client_for(requester).post("/api/v1/purchase-orders/", {
        "department": DepartmentFactory().pk, "vendor": VendorFactory().pk, "currency": "USD",
        "lines": [{"sku": "X", "quantity": 1, "unit_price": "1.00"}],
    }, format="json")
    assert response.status_code == 403


def test_no_update_or_delete_endpoints(api_client, submitted_po):
    url = f"/api/v1/purchase-orders/{submitted_po.pk}/"
    assert api_client.patch(url, {"total": "1.00"}, format="json").status_code == 405
    assert api_client.delete(url).status_code == 405


def test_keyset_pagination_walks_every_row_once(api_client, manager):
    PurchaseOrderFactory.create_batch(7, department=manager.department)
    seen, url = [], "/api/v1/purchase-orders/?page_size=3"
    while url:
        body = api_client.get(url).json()
        seen += [row["id"] for row in body["results"]]
        url = body["next"]
    assert len(seen) == len(set(seen)) == 7
    assert "cursor=" in api_client.get("/api/v1/purchase-orders/?page_size=3").json()["next"]


def test_documented_url_without_trailing_slash(api_client, submitted_po):
    response = api_client.post(f"/api/v1/purchase-orders/{submitted_po.pk}/approve",
                               HTTP_IDEMPOTENCY_KEY=f"7f3c1e0a-approve-{submitted_po.pk}")
    assert response.status_code == 200
    assert api_client.get(response.json()["links"]["self"]).status_code == 200

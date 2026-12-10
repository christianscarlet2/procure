"""Query count is a test, not a hope (D14). Adding a per-row query anywhere in the list path fails CI."""

import pytest

from .factories import PurchaseOrderFactory


@pytest.mark.parametrize("page_size", [1, 50])
def test_po_list_query_count_is_constant(api_client, manager, django_assert_num_queries, page_size):
    PurchaseOrderFactory.create_batch(page_size, department=manager.department, lines=3, approvals=2)
    with django_assert_num_queries(4):   # session, user, PO page with joins + annotations, approvals prefetch
        response = api_client.get(f"/api/v1/purchase-orders/?page_size={page_size}")
    assert response.status_code == 200
    assert len(response.json()["results"]) == page_size
    assert response.json()["results"][0]["line_count"] == 3


@pytest.mark.parametrize("rows", [1, 50])
def test_po_export_query_count_is_constant(api_client, manager, django_assert_num_queries, rows):
    PurchaseOrderFactory.create_batch(rows, department=manager.department, lines=3, approvals=2)
    with django_assert_num_queries(4):   # session, user, one export chunk, approvals prefetch for it
        response = api_client.get("/api/v1/purchase-orders/export/")
    assert len(response.content.decode().splitlines()) == rows + 1


@pytest.mark.parametrize("rows", [1, 50])
def test_graphql_dashboard_query_count_is_constant(api_client, manager, django_assert_num_queries, rows):
    PurchaseOrderFactory.create_batch(rows, department=manager.department, lines=3)
    query = """query($dept: ID!) { department(id: $dept) {
        purchaseOrders(first: 50) { edges { node { id vendor { name } lines { sku quantity unitPrice } } } }
    } }"""
    # session, user, department, PO page with vendor join, lines prefetch
    with django_assert_num_queries(5):
        body = api_client.post("/graphql/", {"query": query, "variables": {"dept": manager.department_id}},
                               format="json").json()
    assert len(body["data"]["department"]["purchaseOrders"]["edges"]) == rows

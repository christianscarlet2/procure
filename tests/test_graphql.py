import pytest

from reporting.limits import query_cost

from .factories import BudgetFactory, PurchaseOrderFactory

pytestmark = pytest.mark.django_db

DASHBOARD = """
query DepartmentSpend($dept: ID!, $after: String) {
  department(id: $dept) {
    budget { period committed remaining }
    purchaseOrders(first: 50, after: $after, status: [SUBMITTED, APPROVED]) {
      edges { node {
        id status total currency
        vendor { name }
        lines { sku quantity unitPrice }
      } }
      pageInfo { endCursor hasNextPage }
    }
  }
}
"""


def gql(client, query, **variables):
    return client.post("/graphql/", {"query": query, "variables": variables}, format="json").json()


def test_dashboard_query_from_the_page(api_client, manager):
    BudgetFactory(department=manager.department)
    PurchaseOrderFactory.create_batch(3, department=manager.department, status="submitted", lines=2)
    PurchaseOrderFactory(department=manager.department, status="draft")
    body = gql(api_client, DASHBOARD, dept=manager.department_id)
    assert "errors" not in body, body
    dept = body["data"]["department"]
    assert dept["budget"]["remaining"] == "50000.00"
    assert len(dept["purchaseOrders"]["edges"]) == 3
    assert {e["node"]["status"] for e in dept["purchaseOrders"]["edges"]} == {"SUBMITTED"}
    assert len(dept["purchaseOrders"]["edges"][0]["node"]["lines"]) == 2


def test_keyset_cursor_pages(api_client, manager):
    PurchaseOrderFactory.create_batch(5, department=manager.department, status="approved")
    q = """query($dept: ID!, $after: String) { department(id: $dept) {
        purchaseOrders(first: 2, after: $after) { edges { node { id } } pageInfo { endCursor hasNextPage } } } }"""
    seen, after = [], None
    while True:
        page = gql(api_client, q, dept=manager.department_id, after=after)["data"]["department"]["purchaseOrders"]
        seen += [e["node"]["id"] for e in page["edges"]]
        if not page["pageInfo"]["hasNextPage"]:
            break
        after = page["pageInfo"]["endCursor"]
    assert len(seen) == len(set(seen)) == 5


def test_schema_is_read_only(api_client):
    body = gql(api_client, 'mutation { approve(id: "1") { id } }')
    assert body["data"] is None and body["errors"]


def test_depth_limit(api_client, manager):
    ok = "query($d: ID!) { department(id: $d) { purchaseOrders { edges { node { department { name } } } } } }"
    assert "errors" not in gql(api_client, ok, d=manager.department_id)
    cyclic = """query($d: ID!) { department(id: $d) { purchaseOrders { edges { node {
        department { purchaseOrders { edges { node { id } } } } } } } } }"""
    body = gql(api_client, cyclic, d=manager.department_id)
    assert body["data"] is None
    assert "depth" in body["errors"][0]["message"]


def test_cost_of_the_page_query_is_under_the_limit():
    from graphql import parse

    assert query_cost(parse(DASHBOARD)) <= 500
    assert query_cost(parse(DASHBOARD.replace("first: 50", "first: 100"))) > 500


def test_cost_limit_rejects_expensive_queries(api_client, manager):
    body = gql(api_client, DASHBOARD.replace("first: 50", "first: 100"), dept=manager.department_id)
    assert body["data"] is None
    assert "cost" in body["errors"][0]["message"]


def test_cost_uses_variables(api_client, manager):
    q = DASHBOARD.replace("first: 50", "first: $n").replace("$after: String", "$after: String, $n: Int!")
    assert "errors" not in gql(api_client, q, dept=manager.department_id, n=10)
    assert "cost" in gql(api_client, q, dept=manager.department_id, n=90)["errors"][0]["message"]

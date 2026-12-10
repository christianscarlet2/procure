import hashlib

import pytest

from api_tokens.models import ApiToken
from org.roles import Role

from .factories import UserFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def service_user():
    return UserFactory(username="svc-erp", role=Role.FINANCE, department=None)


def bearer(raw):
    return {"HTTP_AUTHORIZATION": f"Bearer {raw}"}


def test_only_the_hash_is_stored(service_user):
    token, raw = ApiToken.issue(user=service_user, name="erp", scopes=["po:read"])
    token.refresh_from_db()
    assert raw.startswith("pct_")
    assert token.token_hash == hashlib.sha256(raw.encode()).hexdigest()
    stored = {f.attname: getattr(token, f.attname) for f in ApiToken._meta.fields}
    assert raw not in [str(v) for v in stored.values()]


def test_read_scope_allows_list_but_not_create_or_approve(client, service_user, submitted_po):
    _, raw = ApiToken.issue(user=service_user, name="erp", scopes=["po:read"])
    assert client.get("/api/v1/purchase-orders/", **bearer(raw)).status_code == 200
    assert client.post("/api/v1/purchase-orders/", {}, content_type="application/json",
                       **bearer(raw)).status_code == 403
    assert client.post(f"/api/v1/purchase-orders/{submitted_po.pk}/approve/", **bearer(raw)).status_code == 403


def test_approve_scope_allows_approve(client, service_user, submitted_po):
    _, raw = ApiToken.issue(user=service_user, name="approver-bot", scopes=["po:approve"])
    response = client.post(f"/api/v1/purchase-orders/{submitted_po.pk}/approve/", **bearer(raw))
    assert response.status_code == 200
    assert client.get("/api/v1/purchase-orders/", **bearer(raw)).status_code == 403  # no po:read


def test_revoked_and_unknown_tokens_are_401(client, service_user):
    token, raw = ApiToken.issue(user=service_user, name="erp", scopes=["po:read"])
    token.revoke()
    assert client.get("/api/v1/purchase-orders/", **bearer(raw)).status_code == 401
    assert client.get("/api/v1/purchase-orders/", **bearer("pct_nope")).status_code == 401


def test_token_rows_are_scoped_by_visible_to(client, submitted_po):
    stranger = UserFactory()  # a requester in some other department
    _, raw = ApiToken.issue(user=stranger, name="x", scopes=["po:read"])
    assert client.get("/api/v1/purchase-orders/", **bearer(raw)).json()["results"] == []

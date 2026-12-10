"""The public demo (procure.settings.demo): role sign-in, the state feed, the outage switch, the seed."""

from decimal import Decimal

import pytest
from django.core.management import call_command
from django.test import Client

from demo import accounting as demo_accounting
from integrations import accounting
from integrations.models import OutboxEvent
from integrations.tasks import relay_outbox
from org.models import Budget, User
from purchasing.models import PurchaseOrder

pytestmark = [pytest.mark.urls("demo.urls"), pytest.mark.django_db(transaction=True)]


@pytest.fixture
def seeded():
    call_command("seed_demo")


@pytest.fixture
def demo_client(monkeypatch):
    monkeypatch.setattr(accounting, "_override", demo_accounting.DemoAccountingClient())
    return Client()


def test_seed_builds_a_consistent_company(seeded):
    assert set(User.objects.values_list("username", flat=True)) == {"riley", "maya", "omar", "fran", "sam"}
    assert PurchaseOrder.objects.count() == 8
    assert PurchaseOrder.objects.filter(status="approved").count() == 2
    eng = Budget.objects.get(department__name="Engineering")
    assert eng.committed == Decimal("4350.00")            # the approved laptops, via the real service
    assert OutboxEvent.objects.count() == 2


def test_seed_is_repeatable(seeded):
    call_command("seed_demo")                              # flush must get past PROTECT and the ledger trigger
    assert PurchaseOrder.objects.count() == 8


def test_landing_page_offers_the_people(seeded):
    page = Client().get("/").content.decode()
    for name in ("Riley", "Maya", "Omar", "Fran"):
        assert name in page


def test_role_sign_in_then_scoped_api(seeded):
    c = Client()
    assert c.post("/demo/login/", {"who": "riley"}).status_code == 302
    rows = c.get("/api/v1/purchase-orders/", HTTP_ACCEPT="application/json").json()["results"]
    riley = User.objects.get(username="riley")
    assert rows and all(r["requested_by"] == f"u_{riley.pk}" for r in rows)


def test_unknown_person_is_not_signed_in(seeded):
    c = Client()
    c.post("/demo/login/", {"who": "admin"})
    assert c.get("/demo/state/").status_code == 401


def test_state_feed(seeded):
    c = Client()
    c.post("/demo/login/", {"who": "fran"})
    state = c.get("/demo/state/").json()
    assert state["me"]["role"] == "finance"
    assert state["visible_orders"] == state["all_orders"] == 8
    assert {b["department"] for b in state["budgets"]} == {"Engineering", "Marketing"}


def test_outage_switch_holds_events_and_recovery_sends_them(seeded, demo_client):
    demo_client.post("/demo/login/", {"who": "maya"})
    assert demo_client.post("/demo/accounting/", {"down": "1"}).json() == {"accounting_down": True}
    relay_outbox.apply()
    pending = OutboxEvent.objects.filter(sent_at__isnull=True)
    assert pending.count() == 2 and all(e.attempts == 1 and "demo outage" in e.last_error for e in pending)

    demo_client.post("/demo/accounting/", {"down": "0"})
    pending.update(next_attempt_at=None)                   # skip the backoff wait
    relay_outbox.apply()
    assert OutboxEvent.objects.filter(sent_at__isnull=True).count() == 0

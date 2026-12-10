import pytest
from django.db import DatabaseError, connection, transaction

from inventory import services
from inventory.models import AppendOnly, InventoryLedger
from inventory.selectors import stock_on_hand
from purchasing import services as purchasing
from purchasing.models import PurchaseOrder

from .factories import PurchaseOrderFactory

pytestmark = pytest.mark.django_db


@pytest.fixture
def sent_po(department, requester, manager, budget, finance):
    po = PurchaseOrderFactory(department=department, requested_by=requester, status="submitted",
                              lines=1, lines__quantity=10, lines__sku="TONER")
    purchasing.approve(po.pk, manager)
    purchasing.mark_sent(po.pk, finance)
    return po


def test_partial_then_full_receipt(sent_po, finance):
    line = sent_po.lines.get()
    services.receive(sent_po.pk, line.pk, 4, finance)
    assert PurchaseOrder.objects.get(pk=sent_po.pk).status == "sent"
    services.receive(sent_po.pk, line.pk, 6, finance)
    assert PurchaseOrder.objects.get(pk=sent_po.pk).status == "received"
    assert stock_on_hand("TONER") == 10


def test_over_receipt_is_refused_by_the_database(sent_po, finance):
    line = sent_po.lines.get()
    services.receive(sent_po.pk, line.pk, 8, finance)
    with pytest.raises(purchasing.OverReceipt):
        services.receive(sent_po.pk, line.pk, 3, finance)
    line.refresh_from_db()
    assert line.received_quantity == 8
    assert stock_on_hand("TONER") == 8


def test_cannot_receive_before_sent(submitted_po, finance):
    with pytest.raises(purchasing.InvalidTransition):
        services.receive(submitted_po.pk, submitted_po.lines.first().pk, 1, finance)


def test_ledger_is_append_only_in_the_orm(sent_po, finance):
    services.receive(sent_po.pk, sent_po.lines.get().pk, 1, finance)
    entry = InventoryLedger.objects.get()
    entry.delta = 100
    with pytest.raises(AppendOnly):
        entry.save()
    with pytest.raises(AppendOnly):
        entry.delete()


@pytest.mark.postgres_only
def test_ledger_is_append_only_in_the_database(sent_po, finance):
    services.receive(sent_po.pk, sent_po.lines.get().pk, 1, finance)
    for sql in ("UPDATE inventory_inventoryledger SET delta = 100", "DELETE FROM inventory_inventoryledger"):
        with pytest.raises(DatabaseError, match="append-only"), transaction.atomic(), connection.cursor() as cur:
            cur.execute(sql)
    assert stock_on_hand("TONER") == 1

from django.db import transaction

from audit import services as audit
from purchasing import services as purchasing

from .models import InventoryLedger, Receipt


@transaction.atomic
def receive(po_id: int, line_id: int, quantity: int, user) -> Receipt:
    """Record goods received against a PO line. Over-receiving is refused by a database constraint
    on the line (received_quantity <= quantity), checked under the PO row lock."""
    line = purchasing.record_receipt(po_id, line_id, quantity, user)
    receipt = Receipt.objects.create(po_id=po_id, line_id=line_id, quantity=quantity, received_by=user)
    InventoryLedger.objects.create(sku=line.sku, delta=quantity, receipt=receipt, reason="receipt")
    audit.record(user, receipt, "received", after={"line": line_id, "quantity": quantity})
    return receipt

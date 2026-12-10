"""Read helpers other apps may use without importing inventory.models."""

from django.db.models import Expression, OuterRef, Subquery, Sum
from django.db.models.functions import Coalesce

from .models import InventoryLedger, Receipt


def last_receipt_at(po_ref: Expression | None = None) -> Subquery:
    """Correlated subquery: when the given purchase order was last received into."""
    return Subquery(Receipt.objects.filter(po=po_ref if po_ref is not None else OuterRef("pk"))
                    .order_by("-received_at").values("received_at")[:1])


def stock_on_hand(sku: str) -> int:
    return InventoryLedger.objects.filter(sku=sku).aggregate(total=Coalesce(Sum("delta"), 0))["total"]

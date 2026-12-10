from typing import Any

from .models import PurchaseOrder


class PurchaseOrderEventSchema:
    """The outbox payload contract for po.* events. Money is a string, never a float."""

    version = 1

    @classmethod
    def dump(cls, po: PurchaseOrder) -> dict[str, Any]:
        return {
            "schema": cls.version,
            "id": po.pk,
            "status": po.status,
            "department_id": po.department_id,
            "vendor_external_id": po.vendor.external_id,
            "currency": po.currency,
            "total": str(po.total),
            "lines": [
                {"sku": line.sku, "quantity": line.quantity, "unit_price": str(line.unit_price)}
                for line in po.lines.order_by("id")
            ],
        }

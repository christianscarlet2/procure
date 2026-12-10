from django.conf import settings
from django.db import models


class Receipt(models.Model):
    po = models.ForeignKey("purchasing.PurchaseOrder", on_delete=models.PROTECT, related_name="receipts")
    line = models.ForeignKey("purchasing.POLine", on_delete=models.PROTECT, related_name="receipts")
    quantity = models.PositiveIntegerField()
    received_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    received_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(quantity__gt=0), name="receipt_qty_positive")]
        indexes = [models.Index(fields=["po", "-received_at"], name="receipt_po_received")]


class AppendOnly(Exception):
    pass


class InventoryLedger(models.Model):
    """Append-only stock movements. Stock on hand is SUM(delta), never a mutable counter.

    Enforced twice: here for the ORM, and by a PostgreSQL trigger (migration 0002) for everything else.
    """

    sku = models.CharField(max_length=64)
    delta = models.IntegerField()
    receipt = models.ForeignKey(Receipt, null=True, blank=True, on_delete=models.PROTECT, related_name="+")
    reason = models.CharField(max_length=32)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.CheckConstraint(condition=~models.Q(delta=0), name="ledger_delta_non_zero")]
        indexes = [models.Index(fields=["sku"], name="ledger_sku")]

    def save(self, *args, **kwargs):
        if self.pk is not None:
            raise AppendOnly("InventoryLedger rows cannot be updated")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise AppendOnly("InventoryLedger rows cannot be deleted")

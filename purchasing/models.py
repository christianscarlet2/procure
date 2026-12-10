from decimal import Decimal

from django.conf import settings
from django.db import models

from .querysets import PurchaseOrderQuerySet


class Status(models.TextChoices):
    DRAFT = "draft"; SUBMITTED = "submitted"; APPROVED = "approved"
    REJECTED = "rejected"; SENT = "sent"; RECEIVED = "received"
    CLOSED = "closed"; CANCELLED = "cancelled"


class PurchaseOrder(models.Model):
    Status = Status  # module level so Meta below can see it; still PurchaseOrder.Status

    department = models.ForeignKey("org.Department", on_delete=models.PROTECT)
    vendor = models.ForeignKey("vendors.Vendor", on_delete=models.PROTECT)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.DRAFT)
    currency = models.CharField(max_length=3)
    total = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    revision_of = models.ForeignKey("self", null=True, blank=True, on_delete=models.PROTECT)
    created_at = models.DateTimeField(auto_now_add=True)

    objects = PurchaseOrderQuerySet.as_manager()

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(total__gte=0), name="po_total_non_negative"),
            models.CheckConstraint(condition=models.Q(status__in=Status.values), name="po_status_valid"),
            models.UniqueConstraint(fields=["revision_of"], condition=models.Q(revision_of__isnull=False),
                                    name="po_one_revision_per_parent"),
        ]
        indexes = [
            models.Index(fields=["department", "status", "-created_at"], name="po_dept_status_created"),
            models.Index(fields=["status"], condition=models.Q(status="approved"), name="po_awaiting_send"),
            models.Index(fields=["-created_at", "-id"], name="po_created_id"),
        ]

    def __str__(self) -> str:
        return f"PO {self.pk} ({self.status})"


class POLine(models.Model):
    po = models.ForeignKey(PurchaseOrder, on_delete=models.PROTECT, related_name="lines")
    sku = models.CharField(max_length=64)
    description = models.CharField(max_length=200, blank=True, default="")
    quantity = models.PositiveIntegerField()
    unit_price = models.DecimalField(max_digits=12, decimal_places=2)
    received_quantity = models.PositiveIntegerField(default=0)

    class Meta:
        constraints = [
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="poline_qty_positive"),
            models.CheckConstraint(condition=models.Q(unit_price__gte=0), name="poline_price_non_negative"),
            # B6: a partial receipt can never over-receive, whatever code path writes the row.
            models.CheckConstraint(condition=models.Q(received_quantity__lte=models.F("quantity")),
                                   name="poline_not_over_received"),
        ]

    @property
    def line_total(self) -> Decimal:
        return (self.unit_price * self.quantity).quantize(Decimal("0.01"))


class Approval(models.Model):
    po = models.ForeignKey(PurchaseOrder, on_delete=models.PROTECT, related_name="approvals")
    approver = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["po", "approver"], name="approval_once_per_approver")]


class IdempotencyRecord(models.Model):
    """Stored response for a client-supplied Idempotency-Key, so a retried POST replays, not repeats."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="+")
    key = models.CharField(max_length=128)
    fingerprint = models.CharField(max_length=255)
    response_status = models.PositiveSmallIntegerField()
    response_body = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "key"], name="idempotency_key_per_user")]

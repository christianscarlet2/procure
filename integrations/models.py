from django.db import models


class OutboxEvent(models.Model):
    """Written in the same transaction as the state change it describes (D8)."""

    topic = models.CharField(max_length=64)
    key = models.CharField(max_length=64)
    payload = models.JSONField()
    created_at = models.DateTimeField(auto_now_add=True)
    attempts = models.PositiveIntegerField(default=0)
    next_attempt_at = models.DateTimeField(null=True, blank=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    failed_at = models.DateTimeField(null=True, blank=True)  # permanent rejection: parked for a human
    last_error = models.TextField(blank=True, default="")

    class Meta:
        indexes = [
            models.Index(fields=["id"], condition=models.Q(sent_at__isnull=True, failed_at__isnull=True),
                         name="outbox_pending"),
        ]

    @property
    def idempotency_key(self) -> str:
        return f"procure-{self.pk}"


class WebhookEvent(models.Model):
    """Inbound webhook stored raw before processing; the unique constraint makes replays no-ops."""

    provider = models.CharField(max_length=32)
    event_id = models.CharField(max_length=128)
    payload = models.JSONField()
    received_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=["provider", "event_id"], name="webhook_unique_provider_event"),
        ]

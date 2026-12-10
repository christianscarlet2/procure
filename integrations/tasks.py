import logging

from celery import shared_task
from django.db import transaction
from django.db.models import Q
from django.utils.timezone import now

from vendors import services as vendor_services

from . import accounting
from .backoff import backoff
from .models import OutboxEvent, WebhookEvent

log = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=None, acks_late=True)
def relay_outbox(self, batch_size: int = 100) -> int:
    rate_limited: accounting.RateLimited | None = None
    sent = 0
    with transaction.atomic():
        events = list(OutboxEvent.objects.filter(sent_at__isnull=True, failed_at__isnull=True)
                      .filter(Q(next_attempt_at__isnull=True) | Q(next_attempt_at__lte=now()))
                      .select_for_update(skip_locked=True)        # many workers, no double pick
                      .order_by("id")[:batch_size])
        for ev in events:
            try:
                accounting.post_purchase_order(ev.payload, idempotency_key=f"procure-{ev.pk}")
            except accounting.RateLimited as exc:
                rate_limited = exc                                  # keep what was sent, stop the batch
                break
            except accounting.TransientError as exc:
                ev.attempts += 1
                ev.next_attempt_at = now() + backoff(ev.attempts)   # exponential, jittered, capped
                ev.last_error = str(exc)[:1000]
                ev.save(update_fields=["attempts", "next_attempt_at", "last_error"])
                continue
            except accounting.AccountingError as exc:
                ev.attempts += 1
                ev.failed_at = now()                                # permanent: park it, alert, move on
                ev.last_error = str(exc)[:1000]
                ev.save(update_fields=["attempts", "failed_at", "last_error"])
                log.error("outbox event %s rejected permanently: %s", ev.pk, exc)
                continue
            ev.sent_at = now()
            ev.save(update_fields=["sent_at"])
            sent += 1
    if rate_limited is not None:
        raise self.retry(exc=rate_limited, countdown=rate_limited.retry_after)
    return sent


@shared_task(acks_late=True)
def process_webhook(event_id: int) -> None:
    with transaction.atomic():
        event = WebhookEvent.objects.select_for_update().get(pk=event_id)
        if event.processed_at is not None:
            return
        data = event.payload
        if data.get("type") == "vendor.upserted":
            vendor_services.upsert_vendors([data["vendor"]])
        else:
            log.info("ignoring webhook type %r", data.get("type"))
        event.processed_at = now()
        event.save(update_fields=["processed_at"])


@shared_task(acks_late=True)
def reconcile_vendors() -> int:
    """Nightly: the accounting system owns vendors; re-mirror all of them to catch missed webhooks."""
    return vendor_services.upsert_vendors(accounting.list_vendors())

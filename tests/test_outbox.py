import random
import threading
from datetime import timedelta

import pytest
from django.db import connection, transaction
from django.utils import timezone

from integrations import accounting
from integrations.backoff import CAP_SECONDS, backoff
from integrations.models import OutboxEvent
from integrations.tasks import relay_outbox

pytestmark = pytest.mark.django_db


def make_events(n):
    return [OutboxEvent.objects.create(topic="po.approved", key=str(i), payload={"id": i}) for i in range(n)]


def test_relays_each_event_once(fake_accounting):
    events = make_events(3)
    assert relay_outbox(batch_size=100) == 3
    assert relay_outbox(batch_size=100) == 0
    assert fake_accounting.calls == [f"procure-{e.pk}" for e in events]
    assert OutboxEvent.objects.filter(sent_at__isnull=True).count() == 0


def test_transient_failure_backs_off_and_retries_with_the_same_key(fake_accounting):
    (event,) = make_events(1)
    fake_accounting.failures = [accounting.TransientError("502")]

    assert relay_outbox() == 0
    event.refresh_from_db()
    assert event.attempts == 1 and event.sent_at is None
    assert event.next_attempt_at > timezone.now()
    assert relay_outbox() == 0                      # still backing off: not picked up

    OutboxEvent.objects.filter(pk=event.pk).update(next_attempt_at=timezone.now() - timedelta(seconds=1))
    assert relay_outbox() == 1
    # B7: the key is derived from the event id, so the retry is deduplicated by the provider.
    assert fake_accounting.calls == [f"procure-{event.pk}", f"procure-{event.pk}"]
    assert list(fake_accounting.posted) == [f"procure-{event.pk}"]


def test_a_redelivered_event_does_not_double_post(fake_accounting):
    (event,) = make_events(1)
    relay_outbox()
    OutboxEvent.objects.filter(pk=event.pk).update(sent_at=None)  # e.g. worker died after posting
    relay_outbox()
    assert len(fake_accounting.calls) == 2
    assert len(fake_accounting.posted) == 1


def test_rate_limit_keeps_what_was_sent_and_retries_the_task(fake_accounting):
    first, second, third = make_events(3)
    fake_accounting.failures = []
    original = fake_accounting.post_purchase_order

    def post(payload, *, idempotency_key):
        if idempotency_key == second.idempotency_key:
            raise accounting.RateLimited(retry_after=30)
        return original(payload, idempotency_key=idempotency_key)

    fake_accounting.post_purchase_order = post
    with pytest.raises(accounting.RateLimited):     # called directly, Task.retry re-raises
        relay_outbox()
    assert set(OutboxEvent.objects.filter(sent_at__isnull=False).values_list("pk", flat=True)) == {first.pk}
    second.refresh_from_db()
    assert second.attempts == 0                      # rate limiting is not the event's fault


def test_permanent_rejection_is_parked_not_retried_forever(fake_accounting):
    bad, good = make_events(2)
    fake_accounting.failures = [accounting.AccountingError("400 unknown vendor")]
    assert relay_outbox() == 1
    bad.refresh_from_db()
    assert bad.failed_at is not None and "unknown vendor" in bad.last_error
    assert relay_outbox() == 0


def test_backoff_is_exponential_jittered_and_capped():
    rng = random.Random(7)
    assert timedelta(seconds=1) <= backoff(1, rng=rng) <= timedelta(seconds=2)
    assert timedelta(seconds=8) <= backoff(4, rng=rng) <= timedelta(seconds=16)
    assert backoff(30, rng=rng) <= timedelta(seconds=CAP_SECONDS)
    assert len({backoff(5) for _ in range(20)}) > 1


@pytest.mark.postgres_only
@pytest.mark.django_db(transaction=True)
def test_skip_locked_lets_two_workers_split_the_queue(fake_accounting):
    first, second = make_events(2)
    locked = threading.Event()
    release = threading.Event()

    def other_worker():
        with transaction.atomic():
            list(OutboxEvent.objects.select_for_update().filter(pk=first.pk))
            locked.set()
            release.wait(10)
        connection.close()

    t = threading.Thread(target=other_worker)
    t.start()
    assert locked.wait(10)
    try:
        assert relay_outbox() == 1                  # does not block on, or double-pick, the locked row
        assert fake_accounting.calls == [second.idempotency_key]
    finally:
        release.set()
        t.join()

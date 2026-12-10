import hashlib
import hmac
import json
from unittest import mock

import pytest
from django.conf import settings

from integrations.models import WebhookEvent
from vendors.models import Vendor

pytestmark = pytest.mark.django_db
URL = "/webhooks/accounting/"


def signed(body: dict) -> tuple[bytes, str]:
    raw = json.dumps(body).encode()
    return raw, hmac.new(settings.ACCOUNTING_WEBHOOK_SECRET, raw, hashlib.sha256).hexdigest()


EVENT = {"id": "evt_1", "type": "vendor.upserted",
         "vendor": {"external_id": "ACCT-V1", "name": "Acme Paper", "currency": "USD"}}


def post(client, raw, sig):
    return client.post(URL, raw, content_type="application/json", HTTP_X_SIGNATURE=sig)


def test_bad_signature_is_rejected_and_not_stored(client):
    raw, _ = signed(EVENT)
    assert post(client, raw, "0" * 64).status_code == 401
    assert post(client, raw, "").status_code == 401
    assert not WebhookEvent.objects.exists()


def test_tampered_body_is_rejected(client):
    raw, sig = signed(EVENT)
    assert post(client, raw.replace(b"Acme", b"Evil"), sig).status_code == 401


def test_valid_webhook_is_stored_and_processed(client, django_capture_on_commit_callbacks):
    raw, sig = signed(EVENT)
    with django_capture_on_commit_callbacks(execute=True):
        assert post(client, raw, sig).status_code == 202
    event = WebhookEvent.objects.get(provider="accounting", event_id="evt_1")
    assert event.processed_at is not None
    assert Vendor.objects.get(external_id="ACCT-V1").name == "Acme Paper"


def test_replay_is_a_no_op(client, django_capture_on_commit_callbacks):
    raw, sig = signed(EVENT)
    with mock.patch("integrations.views.process_webhook.delay") as delay, \
            django_capture_on_commit_callbacks(execute=True):
        assert post(client, raw, sig).status_code == 202
        assert post(client, raw, sig).status_code == 202
    assert WebhookEvent.objects.count() == 1
    assert delay.call_count == 1


def test_malformed_but_signed_body_is_400(client):
    raw = b"not json"
    sig = hmac.new(settings.ACCOUNTING_WEBHOOK_SECRET, raw, hashlib.sha256).hexdigest()
    assert post(client, raw, sig).status_code == 400


def test_get_is_not_allowed(client):
    assert client.get(URL).status_code == 405

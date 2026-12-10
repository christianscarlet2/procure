import hashlib
import hmac
import json

from django.conf import settings
from django.db import transaction
from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from .models import WebhookEvent
from .tasks import process_webhook


@csrf_exempt
@require_POST
def accounting_webhook(request):
    sig = request.headers.get("X-Signature", "")
    expected = hmac.new(settings.ACCOUNTING_WEBHOOK_SECRET, request.body, hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected):
        return HttpResponse(status=401)
    try:
        data = json.loads(request.body)
        event_id = str(data["id"])
    except (ValueError, KeyError, TypeError):
        return HttpResponse(status=400)
    event, created = WebhookEvent.objects.get_or_create(      # unique on (provider, event_id)
        provider="accounting", event_id=event_id, defaults={"payload": data})
    if created:
        transaction.on_commit(lambda: process_webhook.delay(event.pk))
    return HttpResponse(status=202)                          # fast ack; replays are no-ops

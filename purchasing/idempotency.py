"""Idempotency-Key handling for POST actions: a retried request replays the first response."""

from functools import wraps

from django.db import IntegrityError, transaction
from rest_framework import status
from rest_framework.response import Response

from .models import IdempotencyRecord

HEADER = "Idempotency-Key"


def _replay(record: IdempotencyRecord) -> Response:
    return Response(record.response_body, status=record.response_status, headers={"Idempotent-Replayed": "true"})


def idempotent(action):
    @wraps(action)
    def wrapper(self, request, *args, **kwargs):
        key = request.headers.get(HEADER)
        if not key:
            return action(self, request, *args, **kwargs)
        if len(key) > 128:
            return Response({"error": "idempotency_key_too_long"}, status=status.HTTP_400_BAD_REQUEST)
        fingerprint = f"{request.method} {request.path}"
        records = IdempotencyRecord.objects.filter(user=request.user, key=key)

        existing = records.first()
        if existing is not None:
            if existing.fingerprint != fingerprint:
                return Response({"error": "idempotency_key_reused"}, status=422)
            return _replay(existing)
        try:
            response = action(self, request, *args, **kwargs)
        except Exception:
            # A concurrent twin with the same key may have won the row lock and finished first.
            twin = records.filter(fingerprint=fingerprint).first()
            if twin is not None:
                return _replay(twin)
            raise
        if 200 <= response.status_code < 300:
            try:
                with transaction.atomic():
                    IdempotencyRecord.objects.create(user=request.user, key=key, fingerprint=fingerprint,
                                                     response_status=response.status_code,
                                                     response_body=response.data)
            except IntegrityError:
                pass
        return response

    return wrapper

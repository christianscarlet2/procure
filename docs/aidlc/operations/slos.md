# Service level objectives

| SLO | Objective | Alert |
|---|---|---|
| API availability | 99.9% non-5xx, 30-day window | Burn rate 14.4x over 1h and 5m, or 6x over 6h and 30m |
| PO list latency | p95 < 300 ms at 2M PO rows | p95 over target for 15 min |
| Accounting sync lag | 99% of approved POs synced within 5 min | Oldest unsent outbox row > 5 min |
| Webhook processing | No event older than 10 min unprocessed | Oldest unprocessed webhook > 10 min |

Saturation alarms: database connections at 70% of max, Celery queue depth, disk at 80%.
Telemetry: OpenTelemetry traces, Sentry errors, JSON logs carrying `request_id` and `po_id`.

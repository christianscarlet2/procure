# U5 Integrations: logical design

## Bolts

| Bolt | Delivered | Hours | Human review caught |
|---|---|---|---|
| B7 | Outbox relay, accounting client, retries | 9 | Idempotency key was random per retry; made deterministic |
| B8 | Webhooks, HMAC check, reconciliation job | 7 | Signature compared with ==; changed to compare_digest |

## Design notes

- `relay_outbox` uses `select_for_update(skip_locked=True)` so many workers never pick the same row.
- Backoff: exponential with jitter, capped; `RateLimited` honours Retry-After.
- Webhook: HMAC-SHA256 checked with `hmac.compare_digest`; unique (provider, event_id) makes replays no-ops; processing is async after commit.

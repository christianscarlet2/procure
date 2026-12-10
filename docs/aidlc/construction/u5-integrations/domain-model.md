# U5 Integrations: domain model

Accounting sync, inbound webhooks, reconciliation.

## Entities and invariants

- OutboxEvent: topic, key, payload, attempts, next_attempt_at, sent_at
- WebhookEvent: provider + event_id unique, raw payload, processed_at
- Invariant: every outbound call carries idempotency key procure-<event id>

## Decisions that shape this unit

- [ADR-008](../../decisions/ADR-008-transactional-outbox-for-the-accounting-sync.md): Transactional outbox for the accounting sync

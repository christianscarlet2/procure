# ADR-008: Transactional outbox for the accounting sync

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Construction |
| Gate | Day 6 |
| Unit | U5 |
| Outcome | **Overrode the AI recommendation** |
| Reversibility | One-way door: data consistency |

## Context

Approved POs must appear in the accounting system; its API rate-limits and has outages.

## AI recommendation

Call the accounting API inside the approve request, and retry on failure.

## Options considered

1. Synchronous call in the request
2. Celery task fired after commit
3. Outbox row in the transaction, Celery relays it

## Decision

The approve transaction writes an outbox row. A Celery task relays pending rows with exponential backoff and an idempotency key derived from the event id. Inbound webhooks are HMAC-verified, stored raw with a unique constraint on the provider event id, and processed asynchronously.

## Rationale

A synchronous call couples our uptime to theirs and can double-post on a timeout. A task fired on_commit can be lost if the broker is down. The outbox guarantees at-least-once delivery, and idempotency makes it effectively once.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a one-way door: any change needs a written migration plan and explicit human approval at a Mob Construction gate.

## Related

- Inception question: "Which system is the source of truth for vendors?" ([questions](../inception/questions.md))
- Inception question: "What happens if accounting is down when a PO is approved?" ([questions](../inception/questions.md))

# ADR-002: v1 is internal-only; the vendor portal waits

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Inception |
| Gate | Day 2 |
| Unit | all |
| Outcome | **Overrode the AI recommendation** |
| Reversibility | Two-way door |

## Context

The AI's story map included vendors logging in to confirm POs and upload invoices.

## AI recommendation

Ship the vendor portal in v1 alongside internal approvals.

## Options considered

1. Internal and external users in v1
2. Internal only, vendor portal as a later unit

## Decision

Cut external users from v1. Vendors get PO PDFs by email; the portal is a later unit with its own threat model.

## Rationale

External users change the security model (tenant isolation, abuse, account recovery). Doing it half-right in v1 would have been worse than not doing it.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a two-way door: it can be revisited cheaply if the context above changes, but the change still needs a superseding ADR.

## Related

- Inception question: "Will vendors log in?" ([questions](../inception/questions.md))

# ADR-009: Keyset pagination on large lists

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Construction |
| Gate | Day 7 |
| Unit | U3 |
| Outcome | Approved the AI proposal (amended) |
| Reversibility | Two-way door |

## Context

PO history is expected to pass 2M rows within three years.

## AI recommendation

Cursor pagination on (created_at, id).

## Options considered

1. Offset pagination
2. Keyset or cursor pagination

## Decision

Accepted, with the composite index to match the filter and sort the dashboard actually uses.

## Rationale

OFFSET scans and discards rows, so deep pages get slower forever, and rows shift between pages during writes.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a two-way door: it can be revisited cheaply if the context above changes, but the change still needs a superseding ADR.

## Related

- Inception question: "How many POs a year, and how long kept?" ([questions](../inception/questions.md))

# ADR-003: REST for writes, GraphQL read-only for the dashboard

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Inception |
| Gate | Day 2 |
| Unit | U6 |
| Outcome | **Overrode the AI recommendation** |
| Reversibility | Two-way door |

## Context

Two consumers: the internal dashboard (many joined reads) and integrations (accounting, ERP exports).

## AI recommendation

GraphQL for everything, including mutations and integrations.

## Options considered

1. REST only
2. GraphQL only
3. REST for writes and integrations, GraphQL read-only

## Decision

The DRF REST API is the system of record for writes and all machine clients. Strawberry GraphQL exposes read-only queries for the dashboard, with query depth and cost limits.

## Rationale

Integrations want stable, versionable, cacheable contracts and webhooks; the dashboard wants flexible reads. Keeping mutations in one place means one permission and validation path.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a two-way door: it can be revisited cheaply if the context above changes, but the change still needs a superseding ADR.

## Related

- See [decision index](README.md)

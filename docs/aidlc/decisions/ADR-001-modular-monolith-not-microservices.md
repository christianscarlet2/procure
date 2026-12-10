# ADR-001: Modular monolith, not microservices

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Inception |
| Gate | Day 1 |
| Unit | all |
| Outcome | **Overrode the AI recommendation** |
| Reversibility | Two-way door, if boundaries hold |

## Context

Six units of work, one engineer, one product team, no independent scaling need yet.

## AI recommendation

Four services (orders, inventory, vendors, notifications) with their own databases, talking over HTTP and events.

## Options considered

1. Microservices from day one
2. Plain Django monolith
3. Modular monolith with enforced boundaries

## Decision

One deployable Django project, one PostgreSQL database, each domain an app with a public services.py. import-linter fails CI if one app imports another app's models directly.

## Rationale

Distributed transactions across PO and inventory would have cost more than the whole v1. The boundaries give the option to extract a service later, along a seam that already exists, when a real scaling or team reason appears.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a two-way door: it can be revisited cheaply if the context above changes, but the change still needs a superseding ADR.

## Related

- See [decision index](README.md)

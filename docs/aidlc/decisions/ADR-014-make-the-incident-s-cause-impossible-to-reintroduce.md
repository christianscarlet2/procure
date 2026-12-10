# ADR-014: Make the incident's cause impossible to reintroduce

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Operations |
| Gate | Day 11 |
| Unit | U3 |
| Outcome | Approved the AI proposal (amended) |
| Reversibility | Two-way door |

## Context

The staging load-test scenario surfaced an N+1, a missing index and connection exhaustion.

## AI recommendation

Fix the three causes.

## Options considered

1. Fix and move on
2. Fix plus guardrails in CI and alerting

## Decision

Accepted the fixes and added the guardrails: query-count assertions on every list, export and GraphQL read, PgBouncer support behind one setting, and a connection-count alarm in the SLO spec.

## Rationale

An incident fixed only once teaches nothing to the next change. A CI check teaches every future diff, including the AI's.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a two-way door: it can be revisited cheaply if the context above changes, but the change still needs a superseding ADR.

## Related

- See [decision index](README.md)

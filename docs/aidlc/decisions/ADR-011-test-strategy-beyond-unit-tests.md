# ADR-011: Test strategy beyond unit tests

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Construction |
| Gate | Day 9 |
| Unit | all |
| Outcome | Approved the AI proposal (amended) |
| Reversibility | Two-way door |

## Context

The AI generated thorough unit tests with factory_boy.

## AI recommendation

pytest-django unit and API tests, 90% coverage.

## Options considered

1. Unit tests only
2. Add concurrency, visibility and query-count tests

## Decision

Accepted and extended: threaded concurrency tests for approval and budget races against real PostgreSQL, a per-role visibility matrix, and query-count guards. Every test was checked by breaking the code it protects and watching it fail. Schema fuzzing and migration tests on production-shaped data are the next additions.

## Rationale

Coverage measures lines run, not failure modes. The bugs that hurt a backend like this are races, contract drift and migrations, so those get their own tests.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a two-way door: it can be revisited cheaply if the context above changes, but the change still needs a superseding ADR.

## Related

- See [decision index](README.md)

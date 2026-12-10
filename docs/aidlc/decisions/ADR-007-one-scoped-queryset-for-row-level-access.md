# ADR-007: One scoped queryset for row-level access

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Construction |
| Gate | Day 5 |
| Unit | U1 |
| Outcome | Approved the AI proposal |
| Reversibility | Two-way door |

## Context

Managers see their department; finance sees all; requesters see their own.

## AI recommendation

A visible_to(user) manager method used by every read path.

## Options considered

1. Per-view permission checks
2. django-guardian object permissions
3. One scoped queryset entry point

## Decision

Accepted. Added a test matrix that runs every list and detail endpoint as each role and asserts the exact rows returned.

## Rationale

A rule implemented once and tested per role is safer than the same rule copied into 30 views.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a two-way door: it can be revisited cheaply if the context above changes, but the change still needs a superseding ADR.

## Related

- Inception question: "Can people see other departments' purchases?" ([questions](../inception/questions.md))

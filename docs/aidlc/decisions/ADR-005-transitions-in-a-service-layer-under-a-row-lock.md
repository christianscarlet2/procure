# ADR-005: Transitions in a service layer under a row lock

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Construction |
| Gate | Day 4 |
| Unit | U3 |
| Outcome | Approved the AI proposal (amended) |
| Reversibility | Two-way door |

## Context

Two managers clicking approve at once must not produce two approvals or two syncs.

## AI recommendation

Service functions with select_for_update and a transition table.

## Options considered

1. Logic in views and signals
2. django-fsm on the model
3. Service layer with explicit lock

## Decision

Accepted, amended: the allowed transitions also live in a CheckConstraint-backed status enum, and the outbox event is written in the same transaction as the status change.

## Rationale

Signals hide side effects and run outside the lock. One function per transition is readable in review and testable with concurrency tests.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a two-way door: it can be revisited cheaply if the context above changes, but the change still needs a superseding ADR.

## Related

- Inception question: "Do budgets block a purchase or just warn?" ([questions](../inception/questions.md))

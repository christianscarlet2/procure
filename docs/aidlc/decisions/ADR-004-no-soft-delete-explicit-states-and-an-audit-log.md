# ADR-004: No soft delete; explicit states and an audit log

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Construction |
| Gate | Day 3 |
| Unit | U3 |
| Outcome | **Overrode the AI recommendation** |
| Reversibility | One-way door: data model |

## Context

The AI added is_deleted to every model as a safety net.

## AI recommendation

Global soft-delete with a default manager that hides deleted rows.

## Options considered

1. Soft delete everywhere
2. Hard delete plus audit log
3. Explicit lifecycle states plus audit log

## Decision

POs have a real state machine (draft, submitted, approved, rejected, sent, received, closed, cancelled). Nothing financial is deleted. A generic audit table records who changed what, with before and after JSON.

## Rationale

Soft delete breaks unique constraints, leaks into every query and join, and hides deleted rows from the code that needs to see them. Cancelled is a business state, not a deletion.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a one-way door: any change needs a written migration plan and explicit human approval at a Mob Construction gate.

## Related

- Inception question: "Can a PO be edited after approval?" ([questions](../inception/questions.md))

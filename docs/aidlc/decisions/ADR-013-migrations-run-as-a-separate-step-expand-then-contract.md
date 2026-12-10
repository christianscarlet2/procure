# ADR-013: Migrations run as a separate step, expand then contract

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Operations |
| Gate | Day 11 |
| Unit | ops |
| Outcome | **Overrode the AI recommendation** |
| Reversibility | One-way door: availability |

## Context

The AI's entrypoint ran migrate on every container start.

## AI recommendation

Auto-migrate in the Docker entrypoint.

## Options considered

1. Migrate on container start
2. One-off migrate task before deploy, expand/contract

## Decision

A one-off ECS task runs migrate before new web tasks start. Schema changes are backward-compatible with the running code (expand), and removals ship a release later (contract). Once tables hold real data, new indexes are built CONCURRENTLY.

## Rationale

Ten containers starting at once race on the same migration, and a locking migration during a rolling deploy takes the API down. Separating them makes deploys boring.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a one-way door: any change needs a written migration plan and explicit human approval at a Mob Construction gate.

## Related

- See [decision index](README.md)

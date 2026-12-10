# Decision log

15 architecture decision records, one per human gate. The AI proposed; a human decided. 9 of the 15 decisions overrode the AI's first recommendation.

| ADR | Phase | Day | Decision | Outcome | Reversibility |
|---|---|---|---|---|---|
| [001](ADR-001-modular-monolith-not-microservices.md) | Inception | 1 | Modular monolith, not microservices | Overrode AI | Two-way door, if boundaries hold |
| [002](ADR-002-v1-is-internal-only-the-vendor-portal-waits.md) | Inception | 2 | v1 is internal-only; the vendor portal waits | Overrode AI | Two-way door |
| [003](ADR-003-rest-for-writes-graphql-read-only-for-the-dashboard.md) | Inception | 2 | REST for writes, GraphQL read-only for the dashboard | Overrode AI | Two-way door |
| [004](ADR-004-no-soft-delete-explicit-states-and-an-audit-log.md) | Construction | 3 | No soft delete; explicit states and an audit log | Overrode AI | One-way door: data model |
| [005](ADR-005-transitions-in-a-service-layer-under-a-row-lock.md) | Construction | 4 | Transitions in a service layer under a row lock | Approved | Two-way door |
| [006](ADR-006-sessions-for-people-hashed-scoped-tokens-for-machines.md) | Construction | 5 | Sessions for people, hashed scoped tokens for machines | Overrode AI | One-way door: security model |
| [007](ADR-007-one-scoped-queryset-for-row-level-access.md) | Construction | 5 | One scoped queryset for row-level access | Approved | Two-way door |
| [008](ADR-008-transactional-outbox-for-the-accounting-sync.md) | Construction | 6 | Transactional outbox for the accounting sync | Overrode AI | One-way door: data consistency |
| [009](ADR-009-keyset-pagination-on-large-lists.md) | Construction | 7 | Keyset pagination on large lists | Approved | Two-way door |
| [010](ADR-010-versioned-cache-keys-not-signal-based-invalidation.md) | Construction | 8 | Versioned cache keys, not signal-based invalidation | Overrode AI | Two-way door |
| [011](ADR-011-test-strategy-beyond-unit-tests.md) | Construction | 9 | Test strategy beyond unit tests | Approved | Two-way door |
| [012](ADR-012-ecs-fargate-not-kubernetes.md) | Operations | 10 | ECS Fargate, not Kubernetes | Overrode AI | Two-way door |
| [013](ADR-013-migrations-run-as-a-separate-step-expand-then-contract.md) | Operations | 11 | Migrations run as a separate step, expand then contract | Overrode AI | One-way door: availability |
| [014](ADR-014-make-the-incident-s-cause-impossible-to-reintroduce.md) | Operations | 11 | Make the incident's cause impossible to reintroduce | Approved | Two-way door |
| [015](ADR-015-alert-on-slo-burn-rate-not-raw-thresholds.md) | Operations | 12 | Alert on SLO burn rate, not raw thresholds | Approved | Two-way door |

## How to add a decision

1. Copy [template.md](template.md) to `ADR-NNN-short-title.md` with the next number.
2. Fill in the AI recommendation **verbatim in substance**, every option that was on the table, and the human decision with its reason.
3. Record the gate in [../audit.md](../audit.md) and link the ADR from the bolt that implements it in [../construction/bolts.md](../construction/bolts.md).
4. To change an earlier decision, write a new ADR with `Status: Supersedes ADR-NNN`, and set the old one's status to `Superseded by ADR-MMM`. Never edit history.

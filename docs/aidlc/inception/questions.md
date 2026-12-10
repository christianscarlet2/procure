# Mob Elaboration: questions and answers

The AI asked 23 clarifying questions during Mob Elaboration (Day 1-2). The eight below changed the architecture; each links to the decision it forced. The remaining fifteen (field lengths, naming, notification copy, CSV column order) were answered inline in [requirements.md](requirements.md).

| # | AI question | Answer | What it changed |
|---|---|---|---|
| Q1 | Can a PO be edited after approval? | No. Changes after approval create a revision that goes back through approval. | Immutable approved rows; revision chain on the PO ([ADR-004](../decisions/ADR-004-no-soft-delete-explicit-states-and-an-audit-log.md)) |
| Q2 | Who approves, and does it depend on amount? | Department managers up to $10k; above that, finance approves. | Threshold in settings; approval policy in one module (policy.py) |
| Q3 | Do budgets block a purchase or just warn? | Block above remaining budget unless finance overrides. | Budget check inside the approval transaction, under lock ([ADR-005](../decisions/ADR-005-transitions-in-a-service-layer-under-a-row-lock.md)) |
| Q4 | Which system is the source of truth for vendors? | Accounting system owns vendor records; we mirror them. | Inbound vendor webhooks and nightly reconciliation ([ADR-008](../decisions/ADR-008-transactional-outbox-for-the-accounting-sync.md)) |
| Q5 | What happens if accounting is down when a PO is approved? | Purchasing must not stop. | Outbox pattern instead of a synchronous call ([ADR-008](../decisions/ADR-008-transactional-outbox-for-the-accounting-sync.md)) |
| Q6 | How many POs a year, and how long kept? | About 120k a year, kept seven years for audit. | Keyset pagination, indexes for the real filters ([ADR-009](../decisions/ADR-009-keyset-pagination-on-large-lists.md)) |
| Q7 | Will vendors log in? | Eventually, not in v1. | Vendor portal moved to a later unit ([ADR-002](../decisions/ADR-002-v1-is-internal-only-the-vendor-portal-waits.md)) |
| Q8 | Can people see other departments' purchases? | Only finance and admins. | Row-level scoping as one queryset entry point ([ADR-007](../decisions/ADR-007-one-scoped-queryset-for-row-level-access.md)) |

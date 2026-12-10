# U3 Purchase orders: domain model

Requests, lines, approvals, budgets, state machine.

## Entities and invariants

- PurchaseOrder (aggregate root): status machine, department, vendor, total NUMERIC(14,2), currency, revision_of
- POLine: sku, quantity > 0, unit_price >= 0
- Approval: approver, at
- Budget: department + period, amount, committed
- Invariants: total = sum of lines; only allowed transitions; one revision per parent; approved POs immutable

## Decisions that shape this unit

- [ADR-004](../../decisions/ADR-004-no-soft-delete-explicit-states-and-an-audit-log.md): No soft delete; explicit states and an audit log
- [ADR-005](../../decisions/ADR-005-transitions-in-a-service-layer-under-a-row-lock.md): Transitions in a service layer under a row lock
- [ADR-009](../../decisions/ADR-009-keyset-pagination-on-large-lists.md): Keyset pagination on large lists
- [ADR-014](../../decisions/ADR-014-make-the-incident-s-cause-impossible-to-reintroduce.md): Make the incident's cause impossible to reintroduce

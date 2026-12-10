# U3 Purchase orders: logical design

## Bolts

| Bolt | Delivered | Hours | Human review caught |
|---|---|---|---|
| B4 | PO, lines, money fields, constraints | 8 | Float in a line-total annotation; made Decimal |
| B5 | Approval transitions, budget check, concurrency tests | 10 | Budget read outside the lock; moved inside |

## Design notes

- Transitions live in `purchasing/services.py`, one function each, `@transaction.atomic` + `select_for_update()` (ADR-005).
- The outbox row is written in the same transaction as the status change (ADR-008).
- Cursor pagination on `(-created_at, -id)` backed by index `po_dept_status_created` (ADR-009).
- `for_list()` keeps the list at a constant query count, asserted in CI (ADR-014).

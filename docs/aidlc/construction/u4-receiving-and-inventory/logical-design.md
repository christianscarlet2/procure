# U4 Receiving and inventory: logical design

## Bolts

| Bolt | Delivered | Hours | Human review caught |
|---|---|---|---|
| B6 | Receipts and inventory ledger | 7 | Partial receipt could over-receive; added a constraint |

## Design notes

- Receipts validate remaining quantity under a lock on the PO line.
- Ledger rows are insert-only; the model refuses update and delete.

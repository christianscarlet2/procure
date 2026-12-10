# U4 Receiving and inventory: domain model

Receipts, partial receipts, append-only stock ledger.

## Entities and invariants

- Receipt: po, line, quantity > 0, received_at
- InventoryLedger (append-only): sku, signed delta, source receipt
- Invariant: sum of receipts per line <= ordered quantity

## Decisions that shape this unit

- Cross-cutting decisions only: see the [decision log](../../decisions/README.md).

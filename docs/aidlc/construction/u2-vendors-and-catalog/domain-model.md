# U2 Vendors and catalog: domain model

Vendor mirror, catalog items, prices, cached reads.

## Entities and invariants

- Vendor (aggregate root, mirrored): external_id unique, name, currency
- CatalogItem: sku, vendor, unit price, active
- Invariant: vendor rows change only through the integration path
- Read model: catalog cached under a version key (ADR-010)

## Decisions that shape this unit

- [ADR-010](../../decisions/ADR-010-versioned-cache-keys-not-signal-based-invalidation.md): Versioned cache keys, not signal-based invalidation

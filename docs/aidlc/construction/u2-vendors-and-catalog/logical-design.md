# U2 Vendors and catalog: logical design

## Bolts

| Bolt | Delivered | Hours | Human review caught |
|---|---|---|---|
| B3 | Vendor and catalog models, versioned cache | 6 | Signal-based invalidation replaced (D10) |

## Design notes

- Catalog reads cached under `catalog:v{version}:{vendor}`; the vendor write service increments the version (ADR-010).
- Bulk imports use `bulk_create`, which is why signal invalidation was rejected.

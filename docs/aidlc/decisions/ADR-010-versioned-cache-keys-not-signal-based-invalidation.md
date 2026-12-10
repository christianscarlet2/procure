# ADR-010: Versioned cache keys, not signal-based invalidation

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Construction |
| Gate | Day 8 |
| Unit | U2 |
| Outcome | **Overrode the AI recommendation** |
| Reversibility | Two-way door |

## Context

The vendor catalog is read on every PO form and changes a few times a day.

## AI recommendation

Cache in Redis and delete keys from post_save signals.

## Options considered

1. No cache
2. Signal invalidation
3. Versioned keys bumped in the write service

## Decision

Catalog reads are cached under a key containing a catalog version number. The vendor write service increments the version in the same code path as the write.

## Rationale

Signals do not fire on queryset.update() or bulk_create, which is exactly how imports write. A version bump cannot be skipped by a bulk path and needs no key enumeration.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a two-way door: it can be revisited cheaply if the context above changes, but the change still needs a superseding ADR.

## Related

- See [decision index](README.md)

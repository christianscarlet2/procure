# ADR-015: Alert on SLO burn rate, not raw thresholds

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Operations |
| Gate | Day 12 |
| Unit | ops |
| Outcome | Approved the AI proposal (amended) |
| Reversibility | Two-way door |

## Context

The AI drafted 20 threshold alerts.

## AI recommendation

CPU, memory, error-count and latency thresholds per service.

## Options considered

1. Threshold alerts
2. SLO burn-rate alerts plus a few saturation alarms

## Decision

Accepted a trimmed version, specified in the operations docs: four SLOs with multi-window burn-rate alerts, plus saturation alarms for database connections, queue depth and disk.

## Rationale

Threshold alerts page on noise and miss slow burns. Burn rate pages when users are actually being hurt at a rate that matters.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a two-way door: it can be revisited cheaply if the context above changes, but the change still needs a superseding ADR.

## Related

- See [decision index](README.md)

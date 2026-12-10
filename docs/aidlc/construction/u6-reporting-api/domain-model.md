# U6 Reporting API: domain model

Read-only GraphQL for the dashboard, CSV exports.

## Entities and invariants

- No new aggregates: read-only projections of U1-U4
- Query depth limit 6, cost limit 500

## Decisions that shape this unit

- [ADR-003](../../decisions/ADR-003-rest-for-writes-graphql-read-only-for-the-dashboard.md): REST for writes, GraphQL read-only for the dashboard

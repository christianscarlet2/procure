# U6 Reporting API: logical design

## Bolts

| Bolt | Delivered | Hours | Human review caught |
|---|---|---|---|
| B9 | GraphQL read API, depth limits, exports | 6 | No query-cost limit on nested lines; added |

## Design notes

- strawberry-graphql-django, read-only schema; mutations are not exposed (ADR-003).
- Every resolver starts from `visible_to(info.context.request.user)`.

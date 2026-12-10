# Bolts

Bolts replace sprints: hours or days, not weeks. Each one takes a slice of a unit through design, code and tests to something working and validated, and ends with a human review of the full diff.

| Bolt | Unit | Delivered | Hours | Human review caught |
|---|---|---|---|---|
| B1 | U1 | Custom user, OIDC login, roles, token model | 6 | Token stored in plain text in the first draft; changed to hashed |
| B2 | U1 | visible_to scoping and per-role test matrix | 5 | Finance role missing from one detail view test |
| B3 | U2 | Vendor and catalog models, versioned cache | 6 | Signal-based invalidation replaced (D10) |
| B4 | U3 | PO, lines, money fields, constraints | 8 | Float in a line-total annotation; made Decimal |
| B5 | U3 | Approval transitions, budget check, concurrency tests | 10 | Budget read outside the lock; moved inside |
| B6 | U4 | Receipts and inventory ledger | 7 | Partial receipt could over-receive; added a constraint |
| B7 | U5 | Outbox relay, accounting client, retries | 9 | Idempotency key was random per retry; made deterministic |
| B8 | U5 | Webhooks, HMAC check, reconciliation job | 7 | Signature compared with ==; changed to compare_digest |
| B9 | U6 | GraphQL read API, depth limits, exports | 6 | No query-cost limit on nested lines; added |
| B10 | ops | Terraform for ECS, RDS and ElastiCache; migrate task; Docker image | 8 | Migrate-on-start entrypoint removed (ADR-013) |
| B11 | ops | Staging incident scenario: N+1, index, pooling | 6 | Guardrails added to CI (ADR-014) |

Total: 78 bolt hours across 12 working days.

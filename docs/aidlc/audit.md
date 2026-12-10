# Audit log

Chronological record of every human gate. The AI appends a line at each gate; the human's decision is quoted in substance.

| Day | Phase | Gate | AI proposed | Human decision |
|---|---|---|---|---|
| 1 | Inception | Intent accepted | Intent restated with stakeholders and success measures | Approved |
| 1 | Inception | Questions | 23 clarifying questions | All answered; 8 changed the architecture ([questions](inception/questions.md)) |
| 1 | Inception | [ADR-001](decisions/ADR-001-modular-monolith-not-microservices.md) | Four services (orders, inventory, vendors, notifications) with their own databases, talking over HTTP and events. | **Overrode:** Modular monolith, not microservices |
| 2 | Inception | [ADR-002](decisions/ADR-002-v1-is-internal-only-the-vendor-portal-waits.md) | Ship the vendor portal in v1 alongside internal approvals. | **Overrode:** v1 is internal-only; the vendor portal waits |
| 2 | Inception | [ADR-003](decisions/ADR-003-rest-for-writes-graphql-read-only-for-the-dashboard.md) | GraphQL for everything, including mutations and integrations. | **Overrode:** REST for writes, GraphQL read-only for the dashboard |
| 3 | Construction | [ADR-004](decisions/ADR-004-no-soft-delete-explicit-states-and-an-audit-log.md) | Global soft-delete with a default manager that hides deleted rows. | **Overrode:** No soft delete; explicit states and an audit log |
| 4 | Construction | [ADR-005](decisions/ADR-005-transitions-in-a-service-layer-under-a-row-lock.md) | Service functions with select_for_update and a transition table. | Approved: Transitions in a service layer under a row lock |
| 5 | Construction | [ADR-006](decisions/ADR-006-sessions-for-people-hashed-scoped-tokens-for-machines.md) | JWT access and refresh tokens for every client, including the browser. | **Overrode:** Sessions for people, hashed scoped tokens for machines |
| 5 | Construction | [ADR-007](decisions/ADR-007-one-scoped-queryset-for-row-level-access.md) | A visible_to(user) manager method used by every read path. | Approved: One scoped queryset for row-level access |
| 6 | Construction | [ADR-008](decisions/ADR-008-transactional-outbox-for-the-accounting-sync.md) | Call the accounting API inside the approve request, and retry on failure. | **Overrode:** Transactional outbox for the accounting sync |
| 7 | Construction | [ADR-009](decisions/ADR-009-keyset-pagination-on-large-lists.md) | Cursor pagination on (created_at, id). | Approved: Keyset pagination on large lists |
| 8 | Construction | [ADR-010](decisions/ADR-010-versioned-cache-keys-not-signal-based-invalidation.md) | Cache in Redis and delete keys from post_save signals. | **Overrode:** Versioned cache keys, not signal-based invalidation |
| 9 | Construction | [ADR-011](decisions/ADR-011-test-strategy-beyond-unit-tests.md) | pytest-django unit and API tests, 90% coverage. | Approved: Test strategy beyond unit tests |
| 10 | Operations | [ADR-012](decisions/ADR-012-ecs-fargate-not-kubernetes.md) | EKS with Helm charts and an ingress controller. | **Overrode:** ECS Fargate, not Kubernetes |
| 11 | Operations | [ADR-013](decisions/ADR-013-migrations-run-as-a-separate-step-expand-then-contract.md) | Auto-migrate in the Docker entrypoint. | **Overrode:** Migrations run as a separate step, expand then contract |
| 11 | Operations | [ADR-014](decisions/ADR-014-make-the-incident-s-cause-impossible-to-reintroduce.md) | Fix the three causes. | Approved: Make the incident's cause impossible to reintroduce |
| 12 | Operations | [ADR-015](decisions/ADR-015-alert-on-slo-burn-rate-not-raw-thresholds.md) | CPU, memory, error-count and latency thresholds per service. | Approved: Alert on SLO burn rate, not raw thresholds |
| 2 | Inception | Units of work | 6 units, build order U1→U6 | Approved |
| 3 | Construction | B1 review | Custom user, OIDC login, roles, token model | Approved after fix: Token stored in plain text in the first draft; changed to hashed |
| 3 | Construction | B2 review | visible_to scoping and per-role test matrix | Approved after fix: Finance role missing from one detail view test |
| 4 | Construction | B3 review | Vendor and catalog models, versioned cache | Approved after fix: Signal-based invalidation replaced (D10) |
| 5 | Construction | B4 review | PO, lines, money fields, constraints | Approved after fix: Float in a line-total annotation; made Decimal |
| 6 | Construction | B5 review | Approval transitions, budget check, concurrency tests | Approved after fix: Budget read outside the lock; moved inside |
| 6 | Construction | B6 review | Receipts and inventory ledger | Approved after fix: Partial receipt could over-receive; added a constraint |
| 7 | Construction | B7 review | Outbox relay, accounting client, retries | Approved after fix: Idempotency key was random per retry; made deterministic |
| 8 | Construction | B8 review | Webhooks, HMAC check, reconciliation job | Approved after fix: Signature compared with ==; changed to compare_digest |
| 9 | Construction | B9 review | GraphQL read API, depth limits, exports | Approved after fix: No query-cost limit on nested lines; added |

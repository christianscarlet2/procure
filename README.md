# Procure

**An internal procurement backend in Python, Django and PostgreSQL, built from an empty repository with the [AI-Driven Development Lifecycle (AI-DLC)](https://aws.amazon.com/blogs/devops/ai-driven-development-life-cycle/).** Departments request purchases, managers approve against budget, approved purchase orders sync to the accounting system through a transactional outbox, and receiving goods updates an append-only inventory ledger.

The AI produced the plans, code, tests and infrastructure. A human made every architecture decision: **15 gates, 9 of which overrode the AI's first recommendation**, each recorded as an ADR in [`docs/aidlc/decisions/`](docs/aidlc/decisions/README.md).

[![CI](https://github.com/christianscarlet2/procure/actions/workflows/ci.yml/badge.svg)](https://github.com/christianscarlet2/procure/actions/workflows/ci.yml) ![Python](https://img.shields.io/badge/python-3.10%2B-1f1f1f) ![Django](https://img.shields.io/badge/django-5.1-1f1f1f) ![PostgreSQL](https://img.shields.io/badge/postgresql-16-1f1f1f) ![Tests](https://img.shields.io/badge/tests-113%20passing-1f6f4a) ![AI-DLC](https://img.shields.io/badge/process-AI--DLC-c8371e) ![License](https://img.shields.io/badge/license-MIT-1f1f1f)

> **Try it live: [procure.scarletbeast.com](https://procure.scarletbeast.com).** Sign in as a requester, manager or finance, create and approve orders through the real API, and take the accounting system down to watch the outbox retry.
>
> **Demonstration project.** Procure was built to show how a backend engagement runs under AI-DLC. The code, migrations, 113 tests, CI workflow, Docker image and Terraform are real and runnable. The live site is a **public demo**, not a production deployment: one server running this repository's Docker image under Docker Compose, with fictional data that resets every 3 hours, a role picker instead of company SSO, and a simulated accounting system ([details](#live-demo)). The AWS production design has **not** been applied: the Operations phase is the designed release procedure, SLOs and a worked staging-incident scenario, the 12-day schedule is the plan it was built to, and latency figures are design targets.

---

## Contents

- [Why this repository exists](#why-this-repository-exists)
- [Quick start](#quick-start)
- [Architecture](#architecture)
- [Domain model and lifecycle](#domain-model-and-lifecycle)
- [API](#api)
- [Security model](#security-model)
- [Integrations: outbox and webhooks](#integrations-outbox-and-webhooks)
- [Performance](#performance)
- [Testing](#testing)
- [Quality gates and CI](#quality-gates-and-ci)
- [Deployment](#deployment)
- [Live demo](#live-demo)
- [Operations](#operations)
- [How it was built: AI-DLC](#how-it-was-built-ai-dlc)
- [Working on this repo with an AI agent](#working-on-this-repo-with-an-ai-agent)
- [Decision record](#decision-record)
- [Project layout](#project-layout)
- [Configuration](#configuration)
- [Extending Procure](#extending-procure)
- [FAQ](#faq)
- [License](#license)

---

## Why this repository exists

Three audiences use it:

| If you are | Start with |
|---|---|
| **A reviewer or hiring manager** | The [decision log](docs/aidlc/decisions/README.md), then [`purchasing/services.py`](purchasing/services.py) and [`tests/test_concurrency.py`](tests/test_concurrency.py) |
| **An engineer running it** | [Quick start](#quick-start), then [API](#api) |
| **An AI coding agent** | [`AGENTS.md`](AGENTS.md), which sends you to the [AI-DLC rules](docs/aidlc/steering/aidlc-rules.md) and [state](docs/aidlc/aidlc-state.md) |

---

## Quick start

**Requirements:** Python 3.10+, Docker (for PostgreSQL 16 and Redis), GNU Make.

```bash
git clone https://github.com/christianscarlet2/procure.git && cd procure
make venv      # .venv with Django, DRF, Celery, test tools
make up        # PostgreSQL 16 on :55432, Redis on :56379 (docker compose)
make migrate
make test      # full suite against real PostgreSQL (make check adds lint, boundaries, migration drift)
make run       # http://127.0.0.1:8000
```

Everything in containers instead (web, Celery worker, Celery beat, PostgreSQL, Redis):

```bash
cp .env.example .env
docker compose up --build
```

<details>
<summary>Without Make</summary>

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
docker compose up -d --wait postgres redis
python manage.py migrate
pytest
```
</details>

---

## Architecture

A **modular monolith** ([ADR-001](docs/aidlc/decisions/ADR-001-modular-monolith-not-microservices.md)): one Django project, one PostgreSQL database, and apps that may only talk to each other through their public `services.py`, enforced in CI by import-linter.

```mermaid
flowchart LR
  U[Staff browser] -->|HTTPS, OIDC session| ALB
  S[Integration] -->|scoped API token| ALB
  ALB --> WEB[Django web<br/>DRF + GraphQL]
  WEB -->|SQL| PGB[PgBouncer]
  PGB --> PG[(PostgreSQL 16)]
  WEB -->|cache, enqueue| R[(Redis)]
  R --> WK[Celery worker + beat]
  WK -->|SQL| PGB
  WK -->|outbox relay, idempotent POST| ACC[Accounting API]
  ACC -->|signed webhook| ALB
```

| App | Unit | Owns |
|---|---|---|
| `org` | U1 | Users, roles, departments, budgets |
| `api_tokens` | U1 | Hashed, scoped machine tokens |
| `vendors` | U2 | Vendor mirror, catalog, versioned cache |
| `purchasing` | U3 | Purchase orders, lines, approvals, transitions |
| `audit` | U3 | Append-only audit log |
| `inventory` | U4 | Receipts, inventory ledger |
| `integrations` | U5 | Outbox, accounting client, webhooks, reconciliation |
| `reporting` | U6 | Read-only GraphQL schema |

---

## Domain model and lifecycle

```mermaid
erDiagram
  DEPARTMENT ||--o{ PURCHASE_ORDER : owns
  VENDOR ||--o{ PURCHASE_ORDER : supplies
  PURCHASE_ORDER ||--|{ PO_LINE : has
  PURCHASE_ORDER ||--o{ APPROVAL : "approved by"
  PO_LINE ||--o{ RECEIPT : "received as"
  RECEIPT ||--|{ INVENTORY_LEDGER : posts
  PURCHASE_ORDER ||--o{ OUTBOX_EVENT : announces
  PURCHASE_ORDER |o--o| PURCHASE_ORDER : "revision of"
```

```mermaid
stateDiagram-v2
  [*] --> draft
  draft --> submitted: submit
  draft --> cancelled: cancel
  submitted --> cancelled: cancel
  submitted --> approved: approve (row lock, budget check, outbox)
  submitted --> rejected: reject
  approved --> sent: mark sent
  approved --> cancelled: cancel
  sent --> received: record receipt
  received --> closed: close
```

Rules the **database** enforces, not just the code ([ADR-004](docs/aidlc/decisions/ADR-004-no-soft-delete-explicit-states-and-an-audit-log.md)):

- `total >= 0` and `status` within the enum (check constraints)
- one revision per approved PO (partial unique constraint)
- money is `NUMERIC(14,2)` plus a currency code, never float
- inventory is an append-only ledger; stock is a sum, not a mutable counter
- nothing financial is deleted; `cancelled` is a state

---

## API

REST (Django REST Framework) is the system of record for writes and machine clients; GraphQL (Strawberry) is read-only for the dashboard ([ADR-003](docs/aidlc/decisions/ADR-003-rest-for-writes-graphql-read-only-for-the-dashboard.md)).

| Method | Path | What it does | Auth / scope |
|---|---|---|---|
| `GET` | `/api/v1/purchase-orders/` | List POs you can see; filter `status`, `department`; cursor pagination | `po:read` |
| `POST` | `/api/v1/purchase-orders/` | Create a draft PO with lines | `po:write` |
| `GET` | `/api/v1/purchase-orders/{id}/` | One PO with lines and approvals | `po:read` |
| `POST` | `/api/v1/purchase-orders/{id}/submit/` | Submit a draft for approval | `po:write` |
| `POST` | `/api/v1/purchase-orders/{id}/approve/` | Approve (row lock, budget check, outbox event); honours `Idempotency-Key` | `po:approve` |
| `POST` | `/api/v1/purchase-orders/{id}/reject/` | Reject with a reason | `po:approve` |
| `GET` | `/api/v1/purchase-orders/export/` | CSV export, constant query count | `po:read` |
| `GET` | `/api/v1/vendors/{id}/catalog/` | Vendor catalog, cached under a versioned key | `signed in` |
| `POST` | `/graphql/` | Read-only GraphQL (depth and cost limited) | `signed in` |
| `POST` | `/webhooks/accounting/` | Signed accounting webhooks (HMAC-SHA256) | `signature` |
| `GET` | `/oidc/authenticate/` | Staff sign-in through the identity provider | `none` |

### Examples

```bash
TOKEN=pct_xxxxxxxx   # issued once, stored only as a SHA-256 hash

# list, newest first, cursor-paginated
curl -H "Authorization: Bearer $TOKEN" "http://127.0.0.1:8000/api/v1/purchase-orders/?status=submitted"

# approve, safely retryable
curl -X POST -H "Authorization: Bearer $TOKEN" \
     -H "Idempotency-Key: approve-4821-7f3c" \
     http://127.0.0.1:8000/api/v1/purchase-orders/4821/approve/
```

Responses use plain HTTP semantics: `409 invalid_transition` when the PO is not in a state that allows the action, `422 over_budget` when the department budget would be exceeded, `403` when the token lacks the scope or the user cannot see the row.

```graphql
query DepartmentSpend($dept: ID!) {
  department(id: $dept) {
    budget { period committed remaining }
    purchaseOrders(first: 50, status: [SUBMITTED, APPROVED]) {
      edges { node { id status total currency vendor { name } } }
      pageInfo { endCursor hasNextPage }
    }
  }
}
```

---

## Security model

| Concern | How | Decision |
|---|---|---|
| People | OIDC sign-in with the company IdP, then Django sessions (Secure, HttpOnly, SameSite, CSRF). Revocable instantly. | [ADR-006](docs/aidlc/decisions/ADR-006-sessions-for-people-hashed-scoped-tokens-for-machines.md) |
| Machines | `Authorization: Bearer pct_…` tokens, shown once, stored as SHA-256, scoped per action (`po:read`, `po:write`, `po:approve`), revocable | ADR-006 |
| Row access | Every read starts from `PurchaseOrder.objects.visible_to(user)`; a per-role test matrix pins the result | [ADR-007](docs/aidlc/decisions/ADR-007-one-scoped-queryset-for-row-level-access.md) |
| Webhooks | HMAC-SHA256 over the raw body, compared with `hmac.compare_digest`; unique event id makes replays no-ops | [ADR-008](docs/aidlc/decisions/ADR-008-transactional-outbox-for-the-accounting-sync.md) |
| Audit | Every state change writes actor, action, before and after | ADR-004 |
| Secrets | Environment only; never in the repo, never logged | [steering rules](docs/aidlc/steering/aidlc-rules.md) |

---

## Integrations: outbox and webhooks

Purchasing never waits on the accounting system ([ADR-008](docs/aidlc/decisions/ADR-008-transactional-outbox-for-the-accounting-sync.md)).

```mermaid
sequenceDiagram
  actor M as Manager
  participant W as Django
  participant DB as PostgreSQL
  participant C as Celery relay
  participant A as Accounting API
  M->>W: POST /approve
  W->>DB: BEGIN, lock PO, check budget, set approved, INSERT outbox, COMMIT
  W-->>M: 200 approved
  loop every few seconds
    C->>DB: SELECT ... FOR UPDATE SKIP LOCKED
    C->>A: POST purchase order (Idempotency-Key: procure-<event id>)
    alt success
      C->>DB: sent_at = now()
    else timeout or 5xx
      C->>DB: attempts += 1, next_attempt_at = backoff
    end
  end
  A->>W: signed webhook (vendor changed)
  W->>DB: INSERT webhook_event (unique provider+event_id)
  W-->>A: 202
```

If the accounting API is down for an hour, approvals keep working; the queue drains when it returns, and the deterministic idempotency key prevents double-posting a PO whose first attempt timed out after it was accepted.

---

## Performance

- **Constant query counts.** The PO list, the CSV export and the GraphQL dashboard query cost the same number of queries at 1 row or 50 (`select_related`, one `Prefetch`, `Subquery` annotations). [`tests/test_query_count.py`](tests/test_query_count.py) fails the build if that changes ([ADR-014](docs/aidlc/decisions/ADR-014-make-the-incident-s-cause-impossible-to-reintroduce.md)).
- **Keyset pagination** on `(-created_at, -id)`, so page 10,000 costs the same as page 1 ([ADR-009](docs/aidlc/decisions/ADR-009-keyset-pagination-on-large-lists.md)).
- **Indexes for the real filters:** `(department, status, -created_at)` and a partial index for POs awaiting send.
- **Versioned cache keys** for the vendor catalog, bumped by the write service, so bulk imports cannot leave stale entries ([ADR-010](docs/aidlc/decisions/ADR-010-versioned-cache-keys-not-signal-based-invalidation.md)).
- **PgBouncer-ready.** The production design puts PgBouncer in transaction mode in front of RDS; set `DB_BEHIND_PGBOUNCER=1` and Django disables server-side cursors accordingly.

---

## Testing

```bash
make test                       # everything, on PostgreSQL
.venv/bin/pytest -k concurrency # one area
.venv/bin/pytest -x -q          # stop at first failure
```

| File | Tests | Proves |
|---|---|---|
| [`test_api.py`](tests/test_api.py) | 10 | REST contract: status codes, errors, pagination, idempotency |
| [`test_catalog_cache.py`](tests/test_catalog_cache.py) | 5 | Versioned cache keys survive bulk imports |
| [`test_concurrency.py`](tests/test_concurrency.py) | 2 | Simultaneous approvals and budget races on real PostgreSQL row locks |
| [`test_demo.py`](tests/test_demo.py) | 7 | The public demo: role sign-in, scoped API, state feed, outage and recovery, repeatable seed |
| [`test_graphql.py`](tests/test_graphql.py) | 7 | Read-only schema, depth limit, scoping |
| [`test_inventory.py`](tests/test_inventory.py) | 5 | Receipts, over-receipt guard, append-only ledger |
| [`test_outbox.py`](tests/test_outbox.py) | 7 | Relay delivery, idempotency keys, backoff, rate limits, SKIP LOCKED |
| [`test_query_count.py`](tests/test_query_count.py) | 6 | Constant query count for list, export and GraphQL at 1 vs 50 rows |
| [`test_tokens.py`](tests/test_tokens.py) | 5 | Token hashing, scopes, revocation, expiry |
| [`test_transitions.py`](tests/test_transitions.py) | 17 | Allowed and forbidden state transitions, revisions, budget rules |
| [`test_visibility.py`](tests/test_visibility.py) | 36 | Per-role matrix: exactly which rows each role sees |
| [`test_webhooks.py`](tests/test_webhooks.py) | 6 | HMAC reject and accept, replay is a no-op, async processing |
| **Total** | **113** | |

Tests run against **real PostgreSQL and Redis**, because the bugs that matter here (races, locks, constraint violations) do not reproduce on SQLite.

---

## Quality gates and CI

Every push and pull request runs [`.github/workflows/ci.yml`](.github/workflows/ci.yml):

1. ruff
2. import-linter (app boundaries, D1)
3. migrations are committed
4. system checks
5. pytest (real PostgreSQL 16, concurrency tests included)
6. build
7. runs as non-root

---

## Deployment

Designed target (validated with `terraform validate`, not applied): **AWS ECS Fargate** with RDS PostgreSQL 16 (Multi-AZ), ElastiCache Redis and an ALB, defined in [`infra/terraform/`](infra/terraform/) ([ADR-012](docs/aidlc/decisions/ADR-012-ecs-fargate-not-kubernetes.md)). One image runs three services: `web` (gunicorn), `worker` (Celery) and `beat`.

Release procedure ([ADR-013](docs/aidlc/decisions/ADR-013-migrations-run-as-a-separate-step-expand-then-contract.md), full version in [deployment.md](docs/aidlc/operations/deployment.md)):

1. CI passes on `main`.
2. Run the one-off `migrate` task. Migrations in a release are **expand-only**: the running code must keep working against the new schema.
3. Deploy; the ECS deployment circuit breaker rolls back automatically on failed health checks.
4. Contracting changes (drops, `NOT NULL` tightening) ship one release later.
5. Large-table indexes are built `CONCURRENTLY`.

---

## Live demo

**[procure.scarletbeast.com](https://procure.scarletbeast.com)** runs this repository with `DJANGO_SETTINGS_MODULE=procure.settings.demo`: the production settings (`DEBUG` off, secure cookies, HSTS, SSL redirect) plus the [`demo`](demo/) app. Nothing in the application's own code paths changes. What the demo adds, and why:

| Demo setting | Instead of | Why |
|---|---|---|
| Role picker on the landing page ([`demo/views.py`](demo/views.py)) | Company SSO over OIDC | There is no company identity provider to sign in to |
| [`DemoAccountingClient`](demo/accounting.py): the fake client plus an outage switch visitors control | A real accounting API | Lets visitors watch the outbox hold events, back off and recover ([ADR-008](docs/aidlc/decisions/ADR-008-transactional-outbox-for-the-accounting-sync.md)) |
| A console page that calls the REST API from the browser, plus a read-only state feed (budgets, outbox, audit) | No UI (Procure is an API) | Makes each rule visible: 403, 409 and 422 responses are shown as they come back |
| DRF browsable API and GraphiQL turned on | JSON only | So the API can be explored in a browser |
| Per-client rate limit (120 requests a minute) | None | Demo visitors share a few accounts |
| `manage.py seed_demo` every 3 hours | Real data | Wipes and reloads a fictional company, through the real services so budgets, outbox and audit agree |

Hosting: one server running the image from this repo's [`Dockerfile`](Dockerfile) as `web` (gunicorn), `worker` and `beat`, with PostgreSQL 16 and Redis 7 containers, behind Apache with a Let's Encrypt certificate. It is a demo host, not the ECS design above. Run the same thing locally with `DJANGO_SETTINGS_MODULE=procure.settings.demo` and `python manage.py seed_demo`; [`tests/test_demo.py`](tests/test_demo.py) covers it.

---

## Operations

| SLO | Objective |
|---|---|
| API availability | 99.9% non-5xx over 30 days |
| PO list latency | p95 under 300 ms at 2M rows |
| Accounting sync lag | 99% of approved POs synced within 5 minutes |
| Webhook processing | no event older than 10 minutes unprocessed |

Alerting is on **SLO burn rate**, plus saturation alarms for connections, queue depth and disk ([ADR-015](docs/aidlc/decisions/ADR-015-alert-on-slo-burn-rate-not-raw-thresholds.md)). Runbook: [PO list latency](docs/aidlc/operations/runbooks/po-list-latency.md). Incident scenario: [staging load test](docs/aidlc/operations/incidents/staging-load-test-po-list.md).

---

## How it was built: AI-DLC

AI-DLC puts the AI at the centre of the lifecycle and reverses the conversation: **the AI proposes, asks and produces; the human answers, decides and approves.** It replaces sprints with **bolts** (hours or days) and epics with **units of work**, and keeps all context in the repository, because models do not remember yesterday's session.

```mermaid
flowchart LR
  I[Intent<br/>one sentence] --> ME{{Mob Elaboration<br/>23 AI questions}}
  ME --> UoW[6 units of work<br/>risks, stories]
  UoW --> MC{{Mob Construction<br/>options and trade-offs}}
  MC --> BO[Bolts B1-B9<br/>model, design, code, tests]
  BO --> OPS[Operations<br/>deploy, SLOs, incident]
  OPS -. guardrails feed back .-> BO
  ME -. ADR .-> L[(docs/aidlc)]
  MC -. ADR .-> L
  OPS -. ADR .-> L
```

| Phase | What happened | Read |
|---|---|---|
| Inception, Day 1-2 | Intent → stories, 23 questions, 6 units, risk register | [inception/](docs/aidlc/inception/) |
| Construction, Day 3-9 | Per unit: domain model → logical design → code → tests, in 9 bolts | [construction/](docs/aidlc/construction/) |
| Operations, Day 10-12 | Terraform for ECS, release procedure, SLOs, and a staging incident scenario turned into CI guardrails (the AWS design is not applied; a single-server [live demo](#live-demo) runs) | [operations/](docs/aidlc/operations/) |

Every human gate is in [`docs/aidlc/audit.md`](docs/aidlc/audit.md). The bolt log records what human review caught in the AI's code each time, from a plain-text token in the first draft to a `==` signature comparison.

---

## Working on this repo with an AI agent

The repository is set up so any coding agent continues the same process:

| Agent | Reads |
|---|---|
| Claude Code | [`CLAUDE.md`](CLAUDE.md) → [`AGENTS.md`](AGENTS.md) |
| Kiro | `.kiro/steering/aidlc-rules.md` (link to the shared rules) |
| Amazon Q Developer | `.amazonq/rules/aidlc-rules.md` (link to the shared rules) |
| Anything else | [`AGENTS.md`](AGENTS.md) |

The rules scale the process to the request: a bug fix needs a failing test and a diff; a new unit needs full Inception; a one-way door needs options, a recommendation, and a **stop** for the human. Try:

> "Read AGENTS.md. Add vendor-portal sign-in as unit U7. Run Inception only and stop at the questions."

---

## Decision record

| # | Decision | Phase | Outcome |
|---|---|---|---|
| [001](docs/aidlc/decisions/ADR-001-modular-monolith-not-microservices.md) | Modular monolith, not microservices | Inception | **Overrode AI** |
| [002](docs/aidlc/decisions/ADR-002-v1-is-internal-only-the-vendor-portal-waits.md) | v1 is internal-only; the vendor portal waits | Inception | **Overrode AI** |
| [003](docs/aidlc/decisions/ADR-003-rest-for-writes-graphql-read-only-for-the-dashboard.md) | REST for writes, GraphQL read-only for the dashboard | Inception | **Overrode AI** |
| [004](docs/aidlc/decisions/ADR-004-no-soft-delete-explicit-states-and-an-audit-log.md) | No soft delete; explicit states and an audit log | Construction | **Overrode AI** |
| [005](docs/aidlc/decisions/ADR-005-transitions-in-a-service-layer-under-a-row-lock.md) | Transitions in a service layer under a row lock | Construction | Approved |
| [006](docs/aidlc/decisions/ADR-006-sessions-for-people-hashed-scoped-tokens-for-machines.md) | Sessions for people, hashed scoped tokens for machines | Construction | **Overrode AI** |
| [007](docs/aidlc/decisions/ADR-007-one-scoped-queryset-for-row-level-access.md) | One scoped queryset for row-level access | Construction | Approved |
| [008](docs/aidlc/decisions/ADR-008-transactional-outbox-for-the-accounting-sync.md) | Transactional outbox for the accounting sync | Construction | **Overrode AI** |
| [009](docs/aidlc/decisions/ADR-009-keyset-pagination-on-large-lists.md) | Keyset pagination on large lists | Construction | Approved |
| [010](docs/aidlc/decisions/ADR-010-versioned-cache-keys-not-signal-based-invalidation.md) | Versioned cache keys, not signal-based invalidation | Construction | **Overrode AI** |
| [011](docs/aidlc/decisions/ADR-011-test-strategy-beyond-unit-tests.md) | Test strategy beyond unit tests | Construction | Approved |
| [012](docs/aidlc/decisions/ADR-012-ecs-fargate-not-kubernetes.md) | ECS Fargate, not Kubernetes | Operations | **Overrode AI** |
| [013](docs/aidlc/decisions/ADR-013-migrations-run-as-a-separate-step-expand-then-contract.md) | Migrations run as a separate step, expand then contract | Operations | **Overrode AI** |
| [014](docs/aidlc/decisions/ADR-014-make-the-incident-s-cause-impossible-to-reintroduce.md) | Make the incident's cause impossible to reintroduce | Operations | Approved |
| [015](docs/aidlc/decisions/ADR-015-alert-on-slo-burn-rate-not-raw-thresholds.md) | Alert on SLO burn rate, not raw thresholds | Operations | Approved |

Template and process for new decisions: [decisions/README.md](docs/aidlc/decisions/README.md).

---

## Project layout

```text
procure/
├── api_tokens/    hashed scoped tokens, DRF auth + permission
├── audit/         append-only audit log
├── demo/          the public demo: role picker, console, outage switch, seed
├── docs/          AI-DLC context: inception, construction, operations, ADRs
├── infra/         Terraform: ECS, RDS, ElastiCache
├── integrations/  outbox, accounting client, relay, webhooks
├── inventory/     receipts, ledger
├── org/           users, roles, departments, budgets
├── procure/       settings, urls, celery
├── purchasing/    POs, lines, approvals, services, querysets, API
├── reporting/     read-only GraphQL
├── tests/         pytest suite (PostgreSQL)
├── vendors/       vendors, catalog, versioned cache
├── .amazonq/      rules link for Amazon Q
├── .github/       CI workflow
├── .kiro/         steering link for Kiro
├── .dockerignore
├── .env.example
├── .gitignore
├── AGENTS.md
├── CLAUDE.md
├── Dockerfile
├── LICENSE
├── Makefile
├── README.md
├── docker-compose.yml
├── manage.py
└── pyproject.toml
```

---

## Configuration

All settings come from the environment (see [`.env.example`](.env.example)).

| Variable | Example |
|---|---|
| `DJANGO_SETTINGS_MODULE` | `procure.settings.base` |
| `DJANGO_DEBUG` | `1` |
| `DJANGO_SECRET_KEY` | `dev-only-not-secret` |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` |
| `DATABASE_URL` | `postgres://procure:procure@localhost:55432/procure` |
| `REDIS_URL` | `redis://localhost:56379/0` |
| `DB_BEHIND_PGBOUNCER` | `0` |
| `OIDC_RP_CLIENT_ID` | `procure` |
| `OIDC_RP_CLIENT_SECRET` | `(secret)` |
| `OIDC_OP_AUTHORIZATION_ENDPOINT` | `https://idp.example.com/authorize` |
| `OIDC_OP_TOKEN_ENDPOINT` | `https://idp.example.com/token` |
| `OIDC_OP_USER_ENDPOINT` | `https://idp.example.com/userinfo` |
| `OIDC_OP_JWKS_ENDPOINT` | `https://idp.example.com/jwks` |
| `ACCOUNTING_CLIENT` | `integrations.accounting.FakeAccountingClient` |
| `ACCOUNTING_BASE_URL` | `https://accounting.example.com/api` |
| `ACCOUNTING_API_KEY` | `(secret)` |
| `ACCOUNTING_WEBHOOK_SECRET` | `dev-webhook-secret` |
| `APPROVAL_FINANCE_THRESHOLD` | `10000.00` |

---

## Extending Procure

- **A new endpoint in an existing unit:** add the behaviour to the unit's `services.py` first (lock, validate, audit, outbox), then a thin view; add a query-count test if it lists anything.
- **A new unit:** run Inception for it (stories, questions, risks) in `docs/aidlc/inception/`, write its domain model and logical design under `docs/aidlc/construction/`, add an import-linter contract, then build it in bolts.
- **A different accounting system:** implement the client interface in `integrations/accounting.py` and point `ACCOUNTING_CLIENT` at it. The outbox and idempotency logic do not change.
- **Changing an accepted decision:** write a new ADR that supersedes the old one. Do not edit history.

---

## FAQ

**Why not microservices?** One engineer, one product team, and no independent scaling need yet. Distributed transactions between purchasing and inventory would have cost more than the whole v1. The import-linter contracts keep the seams clean for a later extraction ([ADR-001](docs/aidlc/decisions/ADR-001-modular-monolith-not-microservices.md)).

**Why sessions instead of JWT?** Browser JWTs cannot be revoked before expiry and tend to end up in `localStorage`. Sessions die the moment someone leaves ([ADR-006](docs/aidlc/decisions/ADR-006-sessions-for-people-hashed-scoped-tokens-for-machines.md)).

**Why no soft delete?** It breaks unique constraints, leaks into every query, and hides rows from the code that needs them. Cancellation is a business state ([ADR-004](docs/aidlc/decisions/ADR-004-no-soft-delete-explicit-states-and-an-audit-log.md)).

**Is the accounting integration real?** The client is an interface with a fake implementation used in development and tests. The outbox, retry, idempotency and webhook handling around it are real and tested.

**Did an AI write this?** The AI produced most of the code and documents; a human reviewed every diff and made every decision listed above. That split is the point of AI-DLC, and the audit log shows where each line was drawn.

---

## License

[MIT](LICENSE).

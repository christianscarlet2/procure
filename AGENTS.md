# Instructions for AI coding agents

This repository is developed with the **AI-Driven Development Lifecycle (AI-DLC)**. You, the agent, produce: plans, questions, code, tests, migrations, infrastructure. A human decides: scope, architecture, security, and every one-way door.

## Read first, in this order
1. `docs/aidlc/steering/aidlc-rules.md`: the rules you must follow here
2. `docs/aidlc/aidlc-state.md`: where the project is
3. `docs/aidlc/audit.md`: every gate so far
4. `docs/aidlc/decisions/README.md`: the 15 accepted ADRs (do not reverse them; supersede with a new ADR only after a human decides)

## Commands
- `make up`: start PostgreSQL and Redis (Docker)
- `make test`: run the full test suite against PostgreSQL
- `make lint`: ruff and import-linter contracts
- `make migrate`: apply migrations

## Non-negotiables
- Reads go through `visible_to(user)`; state changes go through `<app>/services.py` under `select_for_update()`.
- Outbox rows are written in the same transaction as the change they announce; never call a third-party API inside a request.
- Every list or export endpoint has a constant query-count test.
- Secrets and tokens are never stored or logged in clear.
- Migrations are expand-only in the release that introduces them.
- Record each gate you reach in `docs/aidlc/audit.md` and stop for approval.

# Units of work

Units are cohesive, loosely coupled slices that can be built and deployed fairly independently. They are Django apps inside one modular monolith ([ADR-001](../decisions/ADR-001-modular-monolith-not-microservices.md)); import-linter enforces that a unit only touches another through its public `services.py`.

| Unit | Scope | Django apps | Depends on |
|---|---|---|---|
| U1 Identity and access | OIDC sign-in, roles, department scoping, API tokens | org, api_tokens | nothing |
| U2 Vendors and catalog | Vendor mirror, catalog items, prices, cached reads | vendors | U1 |
| U3 Purchase orders | Requests, lines, approvals, budgets, state machine | purchasing, audit | U1, U2 |
| U4 Receiving and inventory | Receipts, partial receipts, append-only stock ledger | inventory | U3 |
| U5 Integrations | Accounting sync, inbound webhooks, reconciliation | integrations | U3, U2 |
| U6 Reporting API | Read-only GraphQL for the dashboard, CSV exports | reporting | U1-U4 |

Build order follows the dependency column. Each unit gets a domain model and a logical design under [../construction/](../construction/) before code.

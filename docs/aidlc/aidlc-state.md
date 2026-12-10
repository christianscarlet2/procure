# AI-DLC state

| Phase | Status |
|---|---|
| Inception | Complete (Day 1-2) |
| Construction | Complete: U1-U6, bolts B1-B9 |
| Operations | Designed: Terraform validated, runbooks and SLOs written, incident scenario reviewed (B10-B11). AWS design not applied; a single-server public demo runs at procure.scarletbeast.com. |

## Units

- [x] U1 Identity and access
- [x] U2 Vendors and catalog
- [x] U3 Purchase orders
- [x] U4 Receiving and inventory
- [x] U5 Integrations
- [x] U6 Reporting API

## Bolts

- [x] B1 Custom user, OIDC login, roles, token model
- [x] B2 visible_to scoping and per-role test matrix
- [x] B3 Vendor and catalog models, versioned cache
- [x] B4 PO, lines, money fields, constraints
- [x] B5 Approval transitions, budget check, concurrency tests
- [x] B6 Receipts and inventory ledger
- [x] B7 Outbox relay, accounting client, retries
- [x] B8 Webhooks, HMAC check, reconciliation job
- [x] B9 GraphQL read API, depth limits, exports
- [x] B10 Deploy
- [x] B11 Incident hardening

## Next candidates (need Inception before any code)

- U7 Vendor portal (external users; new threat model, see ADR-002)
- U8 Invoice three-way match

> An AI agent resuming work reads this file first, then [audit.md](audit.md), then the decision log.

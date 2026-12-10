# Requirements

## User stories

### U1 Identity and access
- **S1.1** As a staff member, I sign in with the company identity provider, so I have no separate password.
  - Given a valid IdP session, when I open Procure, then I am signed in with my department and roles.
  - Given I am removed from the IdP, then my Procure session is revocable immediately.
- **S1.2** As an integration owner, I create an API token limited to named scopes.
  - The token is shown once and stored only as a SHA-256 hash.
  - A request with a token lacking the scope gets 403.

### U2 Vendors and catalog
- **S2.1** As a requester, I pick a vendor and catalog items when raising a request.
- **S2.2** Vendor records mirror the accounting system; local edits are not allowed.

### U3 Purchase orders
- **S3.1** As a requester, I create a draft PO with lines and submit it.
- **S3.2** As a manager, I approve or reject submitted POs for my departments up to $10,000.
  - Given a PO over $10,000 (APPROVAL_FINANCE_THRESHOLD), then only finance can approve it.
  - Given insufficient remaining budget, then approval fails with `over_budget` unless the approver is finance.
  - Given two approvers click at once, then exactly one approval is recorded.
- **S3.3** A change after approval creates a revision that goes back through approval; the approved PO is immutable.
- **S3.4** As anyone, I list POs I can see, filtered by status, newest first, paged by cursor.

### U4 Receiving and inventory
- **S4.1** As a receiver, I record full or partial receipts against PO lines.
  - A receipt can never exceed the ordered quantity.
- **S4.2** Stock on hand is the sum of an append-only ledger.

### U5 Integrations
- **S5.1** An approved PO is posted to the accounting system at least once and effectively exactly once.
- **S5.2** Vendor changes from the accounting system arrive by signed webhook and are applied idempotently.
- **S5.3** A nightly reconciliation reports drift between Procure and accounting.

### U6 Reporting API
- **S6.1** The dashboard reads department spend, budgets and PO lists through a read-only GraphQL API.
- **S6.2** Finance exports PO lists as CSV.

## Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | PO list p95 under 300 ms at 2M PO rows |
| NFR-2 | 99.9% of API requests non-5xx over 30 days |
| NFR-3 | 99% of approved POs synced to accounting within 5 minutes |
| NFR-4 | No webhook event older than 10 minutes unprocessed |
| NFR-5 | Seven-year retention of financial records; nothing financial is deleted |
| NFR-6 | Every state change is audited with actor, before and after |
| NFR-7 | Zero-downtime deploys, including schema changes |

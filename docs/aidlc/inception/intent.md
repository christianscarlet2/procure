# Intent

> Replace the spreadsheet-and-email purchasing process with an internal system where departments request purchases, managers approve against budget, purchase orders sync to the accounting system, and receiving goods updates inventory.

## Stakeholders

| Role | Interest |
|---|---|
| Head of operations (product owner) | Faster approvals, one place to see spend |
| Department managers | Approve within budget, see their department only |
| Finance | Approve large POs, override budgets, trust the accounting sync |
| Requesters | Raise a request without chasing email |
| Accounting system (external) | Receives approved POs, owns vendor master data |

## Success measures

- A request reaches an approval decision without email.
- Approved POs appear in the accounting system within 5 minutes (99%).
- No PO can be approved twice, or approved over budget without finance.
- Department data is never visible across departments.

## Out of scope for v1

- External vendor users (see [ADR-002](../decisions/ADR-002-v1-is-internal-only-the-vendor-portal-waits.md)).
- Invoice matching and payments.

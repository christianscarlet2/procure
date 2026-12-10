# Risk register

| ID | Risk | Likelihood | Impact | Mitigation | Decision |
|---|---|---|---|---|---|
| R1 | Double approval or double sync of the same PO under concurrent clicks | High | High | Row locks on transitions; deterministic idempotency keys on outbound calls | ADR-005, ADR-008 |
| R2 | Accounting API outage blocks purchasing | Medium | High | Transactional outbox; purchasing never waits on the third party | ADR-008 |
| R3 | Department data visible across departments | Medium | High | One scoped queryset entry point, tested per role | ADR-007 |
| R4 | PO list slows as history grows to millions of rows | High | Medium | Keyset pagination, composite indexes, query-count tests in CI | ADR-009, ADR-014 |
| R5 | A migration locks a hot table during deploy | Medium | High | Expand/contract migrations in a separate pre-deploy step | ADR-013 |
| R6 | AI-generated code ships an unreviewed security flaw | Medium | High | Every bolt is human-reviewed; findings logged in bolts.md | ADR-011 |

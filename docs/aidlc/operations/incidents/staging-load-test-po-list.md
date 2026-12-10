# Incident review: PO list latency in the staging load test

**Type:** worked scenario for the Operations phase (the AWS design has not been applied; only a single-server public demo runs). **Phase:** Operations, bolt B11. **Decision:** [ADR-014](../../decisions/ADR-014-make-the-incident-s-cause-impossible-to-reintroduce.md).

## Timeline

| Step | Observation | Conclusion |
|---|---|---|
| Signal | p95 on the PO list over its 300 ms objective; DB CPU flat; connection count at the RDS limit | Not CPU-bound; something holds connections |
| Trace | 52 queries for one page, from a new `last_receipt_date` field added in B8 | N+1 regression; the query-count test covered the list view but not the export path |
| Plan | EXPLAIN ANALYZE showed a sort over a filtered sequential scan | Missing composite index on (department_id, status, created_at DESC) |
| Pool | Each gunicorn and Celery worker held a persistent connection | Connection count grows with task count; needs pooling |
| Fix | Subquery annotation; index added CONCURRENTLY; PgBouncer in transaction mode | Three causes, three reviewed changes |
| Prevent | Query-count assertions on every list and export endpoint; connection alarm at 70% | The class of regression is caught in CI |

## What went well
The SLO caught it before production. Traces made the N+1 obvious.

## What we changed
Guardrails, not just fixes: see ADR-014.

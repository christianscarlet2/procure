# Runbook: PO list latency over SLO

1. **Is it the database?** Check RDS connections and CPU. Connections at the limit with flat CPU means something is holding connections, not slow SQL.
2. **Find a slow trace** for `GET /api/v1/purchase-orders/`. Count the spans: more than 5 queries per request is an N+1.
3. **EXPLAIN (ANALYZE, BUFFERS)** the list query with the real filter. A sort over a sequential scan means the composite index does not match the filter.
4. **Mitigate:** scale web tasks down if connections are exhausted (counter-intuitive but frees the pool); confirm PgBouncer is healthy.
5. **Fix** in a reviewed change; add or extend a `django_assert_num_queries` test for the endpoint.

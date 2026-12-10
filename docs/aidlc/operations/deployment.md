# Deployment

- **Runtime:** one Docker image, three ECS Fargate services: `web` (gunicorn), `worker` (Celery), `beat` (Celery beat) (ADR-012).
- **Data:** RDS PostgreSQL 16 Multi-AZ with point-in-time recovery; ElastiCache Redis (broker and cache). PgBouncer in transaction mode is the planned pooling layer; set `DB_BEHIND_PGBOUNCER=1` when it is in place.
- **Edge:** ALB with TLS and AWS WAF; webhooks arrive through the same ALB.
- **Infrastructure as code:** `infra/terraform/`.

## Release procedure

1. CI on `main` passes: ruff, import-linter contracts, `manage.py check`, `makemigrations --check`, pytest on PostgreSQL 16 and Redis, Docker build with a non-root check.
2. Run the one-off `migrate` ECS task against staging. Migrations must be **expand-only** (backward-compatible with the running code).
3. Deploy staging; run smoke tests.
4. Run `migrate` against production, then deploy with the ECS deployment circuit breaker (automatic rollback).
5. Contract migrations (drops, NOT NULL tightening) ship one release later.

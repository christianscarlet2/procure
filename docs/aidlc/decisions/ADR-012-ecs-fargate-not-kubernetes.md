# ADR-012: ECS Fargate, not Kubernetes

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Operations |
| Gate | Day 10 |
| Unit | ops |
| Outcome | **Overrode the AI recommendation** |
| Reversibility | Two-way door |

## Context

One team, three process types, no platform team.

## AI recommendation

EKS with Helm charts and an ingress controller.

## Options considered

1. EKS
2. ECS Fargate
3. A single EC2 VM with Docker Compose

## Decision

ECS Fargate services for web, worker and beat from one image, RDS PostgreSQL Multi-AZ and ElastiCache Redis, defined in Terraform.

## Rationale

Kubernetes is a product to operate. ECS gives rolling deploys, autoscaling and circuit-breaker rollback with almost no cluster to maintain. The container image stays portable if that changes.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a two-way door: it can be revisited cheaply if the context above changes, but the change still needs a superseding ADR.

## Related

- See [decision index](README.md)

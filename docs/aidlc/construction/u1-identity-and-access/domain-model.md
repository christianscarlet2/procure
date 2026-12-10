# U1 Identity and access: domain model

OIDC sign-in, roles, department scoping, API tokens.

## Entities and invariants

- Department (aggregate root): name, manager, budget periods
- User: identity from OIDC subject, roles {requester, manager, finance, admin}, managed departments
- ApiToken: hashed secret, scopes, owner, revoked_at
- Invariant: a token secret is never stored or logged in clear

## Decisions that shape this unit

- [ADR-006](../../decisions/ADR-006-sessions-for-people-hashed-scoped-tokens-for-machines.md): Sessions for people, hashed scoped tokens for machines
- [ADR-007](../../decisions/ADR-007-one-scoped-queryset-for-row-level-access.md): One scoped queryset for row-level access

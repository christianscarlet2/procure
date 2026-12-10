# ADR-006: Sessions for people, hashed scoped tokens for machines

| Field | Value |
|---|---|
| Status | Accepted |
| Phase | Construction |
| Gate | Day 5 |
| Unit | U1 |
| Outcome | **Overrode the AI recommendation** |
| Reversibility | One-way door: security model |

## Context

Staff use the dashboard; services call the API.

## AI recommendation

JWT access and refresh tokens for every client, including the browser.

## Options considered

1. JWT everywhere
2. Session auth plus API tokens
3. OAuth2 provider

## Decision

Staff sign in through the company identity provider over OIDC, then use secure HttpOnly session cookies with CSRF. Machines get API tokens stored as SHA-256 hashes, each scoped to specific actions and revocable.

## Rationale

JWTs in the browser cannot be revoked before expiry and invite storage in localStorage. Sessions are revocable instantly when someone leaves. Hashed tokens mean a database leak does not leak credentials.

## Consequences

- This decision is binding for every bolt that follows it. An AI agent working in this repo must not reverse it without a new ADR that supersedes this one.
- Classified as a one-way door: any change needs a written migration plan and explicit human approval at a Mob Construction gate.

## Related

- See [decision index](README.md)

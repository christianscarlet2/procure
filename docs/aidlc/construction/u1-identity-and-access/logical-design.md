# U1 Identity and access: logical design

## Bolts

| Bolt | Delivered | Hours | Human review caught |
|---|---|---|---|
| B1 | Custom user, OIDC login, roles, token model | 6 | Token stored in plain text in the first draft; changed to hashed |
| B2 | visible_to scoping and per-role test matrix | 5 | Finance role missing from one detail view test |

## Design notes

- OIDC via mozilla-django-oidc; Django sessions with Secure, HttpOnly, SameSite=Lax cookies and CSRF.
- API tokens: `pct_<secret>` sent as `Authorization: Bearer`, shown once; only sha256 stored; `HasScope.for_actions()` maps viewset actions to scopes (`po:read`, `po:write`, `po:approve`).
- Row scoping: `PurchaseOrder.objects.visible_to(user)` is the only read path (ADR-007).

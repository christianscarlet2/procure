"""OIDC sign-in for staff (D6). The IdP's `groups` claim maps to a Procure role."""

from mozilla_django_oidc.auth import OIDCAuthenticationBackend

from .roles import Role

GROUP_TO_ROLE = {
    "procure-finance": Role.FINANCE,
    "procure-managers": Role.MANAGER,
}


def role_from_claims(claims: dict) -> str:
    groups = set(claims.get("groups") or [])
    for group, role in GROUP_TO_ROLE.items():
        if group in groups:
            return role
    return Role.REQUESTER


class ProcureOIDCBackend(OIDCAuthenticationBackend):
    def create_user(self, claims):
        user = super().create_user(claims)
        return self.update_user(user, claims)

    def update_user(self, user, claims):
        user.first_name = claims.get("given_name", "")
        user.last_name = claims.get("family_name", "")
        user.role = role_from_claims(claims)
        user.save(update_fields=["first_name", "last_name", "role"])
        return user

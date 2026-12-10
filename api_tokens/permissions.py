from rest_framework.permissions import BasePermission

from .models import ApiToken


class HasScope(BasePermission):
    """Scopes constrain machine tokens; people are governed by their role and visible_to.

    Usage: HasScope.for_actions(list="po:read", create="po:write"). An action with no scope
    listed is denied to tokens (default deny).
    """

    action_scopes: dict[str, str] = {}

    @classmethod
    def for_actions(cls, **action_scopes: str) -> type["HasScope"]:
        return type("HasScopeFor", (cls,), {"action_scopes": action_scopes})

    def has_permission(self, request, view) -> bool:
        if not isinstance(request.auth, ApiToken):
            return True
        scope = self.action_scopes.get(getattr(view, "action", None))
        return scope is not None and request.auth.has_scope(scope)

from rest_framework.throttling import SimpleRateThrottle


class VisitorRateThrottle(SimpleRateThrottle):
    """Per client address. Demo visitors share a handful of accounts, so a per-user rate would let
    one visitor exhaust everyone's allowance."""

    scope = "visitor"

    def get_cache_key(self, request, view):
        # Cloudflare -> Apache -> gunicorn: Cloudflare names the client; fall back to DRF's own guess.
        ident = request.META.get("HTTP_CF_CONNECTING_IP") or self.get_ident(request)
        return self.cache_format % {"scope": self.scope, "ident": ident}

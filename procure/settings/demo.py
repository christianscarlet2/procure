"""The public demo at procure.scarletbeast.com: production settings plus the demo app.

What differs from a real deployment, and why:
- People pick a demo role on the landing page (demo.views.login_as) instead of signing in through
  the company IdP over OIDC; there is no IdP to sign in to.
- The accounting system is DemoAccountingClient: the fake client, with an outage switch visitors
  can flip to watch the outbox hold and retry events (D8).
- The DRF browsable API and GraphiQL are on, so the API can be explored in a browser.
- Every API call is rate limited, and the data is reset on a schedule (manage.py seed_demo).
"""

import os

from .prod import *  # noqa: F403
from .prod import INSTALLED_APPS, REST_FRAMEWORK, env

INSTALLED_APPS = [*INSTALLED_APPS, "demo"]
ROOT_URLCONF = "demo.urls"
ACCOUNTING_CLIENT = "demo.accounting.DemoAccountingClient"
CSRF_TRUSTED_ORIGINS = [f"https://{h}" for h in ALLOWED_HOSTS]  # noqa: F405
GRAPHQL_GRAPHIQL = True
STATIC_ROOT = env("STATIC_ROOT", os.path.join(os.sep, "static"))
SESSION_COOKIE_AGE = 60 * 60 * 3

REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer",
                                 "rest_framework.renderers.BrowsableAPIRenderer"],
    "DEFAULT_THROTTLE_CLASSES": ["demo.throttling.VisitorRateThrottle"],
    "DEFAULT_THROTTLE_RATES": {"visitor": "120/min"},
}

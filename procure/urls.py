from django.urls import include, path

from integrations.views import accounting_webhook
from reporting.views import graphql_view

urlpatterns = [
    path("api/v1/", include("purchasing.urls")),
    path("api/v1/", include("vendors.urls")),
    path("graphql/", graphql_view, name="graphql"),
    path("webhooks/accounting/", accounting_webhook, name="accounting-webhook"),
    path("oidc/", include("mozilla_django_oidc.urls")),
]

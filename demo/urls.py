"""Root URLconf for the public demo: the real application's URLs, plus the demo's own pages."""

from django.urls import include, path

from . import views

urlpatterns = [
    path("", views.index, name="demo-index"),
    path("demo/login/", views.login_as, name="demo-login"),
    path("demo/logout/", views.logout_view, name="demo-logout"),
    path("demo/state/", views.state, name="demo-state"),
    path("demo/accounting/", views.set_accounting, name="demo-accounting"),
    path("", include("procure.urls")),
]

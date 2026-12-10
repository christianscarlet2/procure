"""The public demo's own pages: a role picker instead of SSO, a console that drives the real API,
and a read-only state feed (budgets, outbox, audit) so visitors can see what each call did."""

from __future__ import annotations

from django.contrib.auth import login, logout
from django.core.cache import cache
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_POST

from audit.models import AuditLog
from integrations.models import OutboxEvent
from org.models import Budget, Department, User
from org.services import current_period
from purchasing.models import PurchaseOrder
from vendors.models import CatalogItem, Vendor

from . import accounting
from .people import PEOPLE


@require_GET
def index(request):
    user = request.user if request.user.is_authenticated else None
    return render(request, "demo/index.html", {"people": PEOPLE, "me": user})


@require_POST
def login_as(request):
    username = request.POST.get("who", "")
    if username not in PEOPLE:
        return redirect("/")
    user = User.objects.filter(username=username, is_active=True).first()
    if user is None:
        return redirect("/?missing=1")
    login(request, user, backend="django.contrib.auth.backends.ModelBackend")
    return redirect("/#console")


@require_POST
def logout_view(request):
    logout(request)
    return redirect("/")


def _iso(dt):
    return dt.isoformat() if dt else None


@require_GET
def state(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "sign in as one of the demo people first"}, status=401)
    me = request.user
    period = current_period()
    budgets = [{"department": b.department.name, "amount": str(b.amount), "committed": str(b.committed),
                "remaining": str(b.remaining)}
               for b in Budget.objects.filter(period=period).select_related("department").order_by("department__name")]
    now = timezone.now()
    outbox = []
    for ev in OutboxEvent.objects.order_by("-id")[:12]:
        status = ("sent" if ev.sent_at else "parked" if ev.failed_at else
                  "retrying" if ev.attempts else "pending")
        outbox.append({"id": ev.pk, "topic": ev.topic, "po": ev.key, "status": status, "attempts": ev.attempts,
                       "idempotency_key": ev.idempotency_key, "created_at": _iso(ev.created_at),
                       "sent_at": _iso(ev.sent_at), "last_error": ev.last_error,
                       "next_in": max(0, round((ev.next_attempt_at - now).total_seconds()))
                       if ev.next_attempt_at and not ev.sent_at else None})
    names = dict(User.objects.values_list("pk", "first_name"))
    audit = [{"at": _iso(a.at), "who": names.get(a.actor_id, "system"), "action": a.action,
              "object": f"{a.object_type.split('.')[-1]} {a.object_id}", "after": a.after}
             for a in AuditLog.objects.order_by("-id")[:15]]
    return JsonResponse({
        "me": {"id": f"u_{me.pk}", "name": me.first_name, "username": me.username, "role": me.role,
               "department": me.department.name if me.department else None,
               "department_id": me.department_id,
               "manages": list(me.managed_departments.values_list("name", flat=True))},
        "users": {f"u_{pk}": n for pk, n in names.items()},
        "departments": list(Department.objects.order_by("name").values("id", "name")),
        "vendors": [{"id": v.pk, "name": v.name,
                     "items": [{"sku": i.sku, "name": i.name, "unit_price": str(i.unit_price)}
                               for i in v.catalog_items.all()]}
                    for v in Vendor.objects.filter(is_active=True).prefetch_related("catalog_items").order_by("name")],
        "visible_orders": PurchaseOrder.objects.visible_to(me).count(),
        "all_orders": PurchaseOrder.objects.count(),
        "budgets": budgets,
        "accounting_down": accounting.is_down(),
        "outbox": outbox,
        "audit": audit,
        "catalog_items": CatalogItem.objects.count(),
        "reset_every_hours": 3,
        "seeded_at": cache.get("demo:seeded-at"),
    })


@require_POST
def set_accounting(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "sign in first"}, status=401)
    accounting.set_down(request.POST.get("down") == "1")
    return JsonResponse({"accounting_down": accounting.is_down()})

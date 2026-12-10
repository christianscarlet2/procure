from __future__ import annotations

from typing import TYPE_CHECKING

from django.db import models
from django.db.models import Count, Prefetch

from inventory.selectors import last_receipt_at
from org.roles import Role

if TYPE_CHECKING:
    from org.models import User


class PurchaseOrderQuerySet(models.QuerySet):
    def visible_to(self, user: User) -> PurchaseOrderQuerySet:
        """The one entry point for row-level access (D7). Every view, serializer, export and
        GraphQL resolver gets its rows from here."""
        if user.has_role(Role.FINANCE) or user.is_superuser:
            return self
        if user.has_role(Role.MANAGER):
            return self.filter(department__in=user.managed_departments.all())
        return self.filter(requested_by=user)

    def for_list(self) -> PurchaseOrderQuerySet:
        from .models import Approval

        return (self.select_related("vendor", "department", "requested_by")
                    .prefetch_related(Prefetch("approvals", queryset=Approval.objects.select_related("approver")))
                    .annotate(line_count=Count("lines"),
                              last_receipt_at=last_receipt_at())
                    .order_by("-created_at", "-id"))

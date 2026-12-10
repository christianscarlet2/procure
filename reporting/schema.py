"""Read-only GraphQL for the dashboard (D3). There is no Mutation type: writes go through REST.

Every purchase order comes from PurchaseOrder.objects.visible_to(user) (D7).
reporting is the read side: it may read any app's models; nothing imports reporting.
"""

from __future__ import annotations

import base64
from datetime import datetime
from decimal import Decimal
from enum import Enum

import strawberry
import strawberry_django
from django.conf import settings
from django.db.models import Prefetch, Q
from strawberry.extensions import QueryDepthLimiter
from strawberry.types import Info

from org.models import Budget, Department
from org.services import current_period
from purchasing.models import POLine, PurchaseOrder
from vendors.models import Vendor

from .limits import QueryCostLimiter

MAX_FIRST = 100


@strawberry.enum
class POStatus(Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    APPROVED = "approved"
    REJECTED = "rejected"
    SENT = "sent"
    RECEIVED = "received"
    CLOSED = "closed"
    CANCELLED = "cancelled"


@strawberry_django.type(Vendor)
class VendorType:
    id: strawberry.ID
    name: str


@strawberry_django.type(POLine)
class POLineType:
    sku: str
    quantity: int
    unit_price: Decimal


@strawberry_django.type(Budget)
class BudgetType:
    period: str
    amount: Decimal
    committed: Decimal

    @strawberry_django.field
    def remaining(self, root: Budget) -> Decimal:
        return root.remaining


@strawberry_django.type(PurchaseOrder)
class PurchaseOrderType:
    id: strawberry.ID
    total: Decimal
    currency: str
    created_at: datetime

    @strawberry_django.field
    def status(self, root: PurchaseOrder) -> POStatus:
        return POStatus(root.status)

    @strawberry_django.field
    def vendor(self, root: PurchaseOrder) -> VendorType:
        return root.vendor  # select_related

    @strawberry_django.field
    def lines(self, root: PurchaseOrder) -> list[POLineType]:
        return list(root.lines.all())  # prefetched

    @strawberry_django.field
    def department(self, root: PurchaseOrder) -> DepartmentType:
        return root.department  # select_related; makes the schema cyclic, hence the depth limit


@strawberry.type
class POEdge:
    cursor: str
    node: PurchaseOrderType


@strawberry.type
class PageInfo:
    end_cursor: str | None
    has_next_page: bool


@strawberry.type
class POConnection:
    edges: list[POEdge]
    page_info: PageInfo


def _encode(po: PurchaseOrder) -> str:
    return base64.urlsafe_b64encode(f"{po.created_at.isoformat()}|{po.pk}".encode()).decode()


def _decode(cursor: str) -> tuple[datetime, int]:
    created, pk = base64.urlsafe_b64decode(cursor.encode()).decode().split("|")
    return datetime.fromisoformat(created), int(pk)


def _user(info: Info):
    return info.context.request.user


@strawberry_django.type(Department)
class DepartmentType:
    id: strawberry.ID
    name: str

    @strawberry_django.field
    def budget(self, root: Department) -> BudgetType | None:
        return Budget.objects.filter(department=root, period=current_period()).first()

    @strawberry_django.field
    def purchase_orders(self, root: Department, info: Info, first: int = 50, after: str | None = None,
                        status: list[POStatus] | None = None) -> POConnection:
        first = max(1, min(first, MAX_FIRST))
        qs = (PurchaseOrder.objects.visible_to(_user(info)).filter(department=root)
              .select_related("vendor", "department").prefetch_related(Prefetch("lines", POLine.objects.order_by("id")))
              .order_by("-created_at", "-id"))
        if status:
            qs = qs.filter(status__in=[s.value for s in status])
        if after:
            created, pk = _decode(after)
            qs = qs.filter(Q(created_at__lt=created) | Q(created_at=created, pk__lt=pk))  # keyset, no OFFSET
        rows = list(qs[: first + 1])
        page = rows[:first]
        return POConnection(
            edges=[POEdge(cursor=_encode(po), node=po) for po in page],
            page_info=PageInfo(end_cursor=_encode(page[-1]) if page else None, has_next_page=len(rows) > first),
        )


def visible_departments(user):
    if user.is_finance:
        return Department.objects.all()
    return Department.objects.filter(Q(pk=user.department_id) | Q(manager=user))


@strawberry.type
class Query:
    @strawberry.field
    def department(self, info: Info, id: strawberry.ID) -> DepartmentType | None:
        return visible_departments(_user(info)).filter(pk=id).first()

    @strawberry.field
    def purchase_order(self, info: Info, id: strawberry.ID) -> PurchaseOrderType | None:
        return (PurchaseOrder.objects.visible_to(_user(info)).select_related("vendor", "department")
                .prefetch_related("lines").filter(pk=id).first())


schema = strawberry.Schema(
    query=Query,
    extensions=[
        lambda: QueryDepthLimiter(max_depth=settings.GRAPHQL_MAX_DEPTH),
        lambda: QueryCostLimiter(max_cost=settings.GRAPHQL_MAX_COST),
    ],
)

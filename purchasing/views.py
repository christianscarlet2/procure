import csv

from django.http import HttpResponse
from rest_framework import mixins, status, viewsets
from rest_framework.decorators import action
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from api_tokens.permissions import HasScope
from org.services import NoBudget

from . import services
from .idempotency import idempotent
from .models import PurchaseOrder
from .pagination import KeysetPagination
from .policy import NotAllowed
from .serializers import POCreateSerializer, POSerializer

EXPORT_COLUMNS = ["id", "status", "department", "vendor", "total", "currency", "line_count", "approvals",
                  "last_receipt_at", "created_at"]


class POViewSet(mixins.CreateModelMixin, mixins.ListModelMixin, mixins.RetrieveModelMixin,
                viewsets.GenericViewSet):
    """No update, no destroy: approved rows are immutable and nothing financial is deleted (D4)."""

    permission_classes = [IsAuthenticated, HasScope.for_actions(
        list="po:read", retrieve="po:read", export="po:read",
        create="po:write", submit="po:write",
        approve="po:approve", reject="po:approve",
    )]
    pagination_class = KeysetPagination

    def get_queryset(self):
        qs = PurchaseOrder.objects.visible_to(self.request.user).for_list()
        if statuses := self.request.query_params.get("status"):
            qs = qs.filter(status__in=statuses.split(","))
        return qs

    def get_serializer_class(self):
        return POCreateSerializer if self.action == "create" else POSerializer

    def handle_exception(self, exc):
        if isinstance(exc, PurchaseOrder.DoesNotExist):
            return Response({"error": "not_found"}, status=status.HTTP_404_NOT_FOUND)
        if isinstance(exc, services.InvalidTransition):
            return Response({"error": "invalid_transition", "from": exc.from_status}, status=status.HTTP_409_CONFLICT)
        if isinstance(exc, services.OverBudget):
            return Response({"error": "over_budget", "remaining": str(exc.remaining)}, status=422)
        if isinstance(exc, NoBudget):
            return Response({"error": "no_budget", "period": exc.period}, status=422)
        if isinstance(exc, services.EmptyOrder):
            return Response({"error": "empty_order"}, status=422)
        if isinstance(exc, NotAllowed):
            return Response({"error": "not_allowed", "detail": str(exc)}, status=status.HTTP_403_FORBIDDEN)
        return super().handle_exception(exc)

    def _detail(self, po_id: int, code: int = status.HTTP_200_OK) -> Response:
        po = self.get_queryset().get(pk=po_id)
        return Response(POSerializer(po).data, status=code)

    def create(self, request, *args, **kwargs):
        serializer = POCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        po = services.create_draft(request.user, department_id=data["department"], vendor_id=data["vendor"],
                                   currency=data["currency"], lines=data["lines"])
        return self._detail(po.pk, status.HTTP_201_CREATED)

    @action(detail=True, methods=["post"])
    @idempotent
    def submit(self, request, pk=None):
        return self._detail(services.submit(int(pk), request.user).pk)

    @action(detail=True, methods=["post"])
    @idempotent
    def approve(self, request, pk=None):
        return self._detail(services.approve(int(pk), request.user).pk)

    @action(detail=True, methods=["post"])
    @idempotent
    def reject(self, request, pk=None):
        reason = str(request.data.get("reason", ""))[:500]
        return self._detail(services.reject(int(pk), request.user, reason).pk)

    @action(detail=False, methods=["get"])
    def export(self, request):
        """CSV of every visible PO. Same scoped queryset, same constant query count per chunk (D14)."""
        response = HttpResponse(content_type="text/csv")
        response["Content-Disposition"] = 'attachment; filename="purchase-orders.csv"'
        writer = csv.writer(response)
        writer.writerow(EXPORT_COLUMNS)
        for po in self.get_queryset().iterator(chunk_size=2000):
            writer.writerow([po.pk, po.status, po.department.name, po.vendor.name, po.total, po.currency,
                             po.line_count, len(po.approvals.all()),
                             po.last_receipt_at.isoformat() if po.last_receipt_at else "",
                             po.created_at.isoformat()])
        return response

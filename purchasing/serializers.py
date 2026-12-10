from rest_framework import serializers

from .models import PurchaseOrder


class POLineInputSerializer(serializers.Serializer):
    sku = serializers.CharField(max_length=64)
    description = serializers.CharField(max_length=200, required=False, default="")
    quantity = serializers.IntegerField(min_value=1)
    unit_price = serializers.DecimalField(max_digits=12, decimal_places=2, min_value=0)


class POCreateSerializer(serializers.Serializer):
    department = serializers.IntegerField()
    vendor = serializers.IntegerField()
    currency = serializers.RegexField(r"^[A-Z]{3}$")
    lines = POLineInputSerializer(many=True, allow_empty=False)


class POSerializer(serializers.ModelSerializer):
    """Reads only what PurchaseOrder.objects.for_list() already loaded: no per-row queries."""

    department = serializers.CharField(source="department.name")
    vendor = serializers.CharField(source="vendor.name")
    requested_by = serializers.SerializerMethodField()
    line_count = serializers.IntegerField(read_only=True)
    last_receipt_at = serializers.DateTimeField(read_only=True, allow_null=True)
    approvals = serializers.SerializerMethodField()
    links = serializers.SerializerMethodField()

    class Meta:
        model = PurchaseOrder
        fields = ["id", "status", "total", "currency", "department", "vendor", "requested_by", "line_count",
                  "last_receipt_at", "created_at", "approvals", "links"]

    def get_requested_by(self, po) -> str:
        return f"u_{po.requested_by_id}"

    def get_approvals(self, po) -> list[dict]:
        return [{"by": f"u_{a.approver_id}", "at": serializers.DateTimeField().to_representation(a.at)}
                for a in po.approvals.all()]

    def get_links(self, po) -> dict:
        return {"self": f"/api/v1/purchase-orders/{po.pk}"}

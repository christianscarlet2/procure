from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response

from . import services


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def vendor_catalog(request, vendor_id: int):
    return Response({"vendor": vendor_id, "version": services.catalog_version(),
                     "items": services.get_catalog(vendor_id)})

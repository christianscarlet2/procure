from rest_framework.pagination import CursorPagination


class KeysetPagination(CursorPagination):
    """Keyset pagination on (created_at, id) (D9). Backed by the po_created_id and
    po_dept_status_created indexes; no OFFSET scans, no rows shifting between pages."""

    ordering = ("-created_at", "-id")
    page_size = 50
    page_size_query_param = "page_size"
    max_page_size = 100

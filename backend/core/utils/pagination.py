"""Small page-number pagination: keeps responses bounded when an organization has 10,000 members."""
from rest_framework.request import Request

DEFAULT_PAGE_SIZE = 25
MAX_PAGE_SIZE = 100


def paginate(request: Request, queryset, serializer_cls) -> dict:
    try:
        page = max(1, int(request.query_params.get("page", 1)))
        size = min(MAX_PAGE_SIZE, max(1, int(request.query_params.get("page_size", DEFAULT_PAGE_SIZE))))
    except ValueError:
        page, size = 1, DEFAULT_PAGE_SIZE
    count = queryset.count()
    start = (page - 1) * size
    rows = queryset[start:start + size]
    return {"count": count, "page": page, "page_size": size, "results": serializer_cls(rows, many=True).data}

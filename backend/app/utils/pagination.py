"""Pagination helper."""

from __future__ import annotations

from math import ceil
from typing import Any, Dict, List


def paginate_list(items: List[Any], page: int = 1, page_size: int = 20) -> Dict[str, Any]:
    page = max(1, page)
    page_size = max(1, min(100, page_size))
    total = len(items)
    pages = max(1, ceil(total / page_size)) if total else 1
    start = (page - 1) * page_size
    end = start + page_size
    return {
        "items": items[start:end],
        "total": total,
        "page": page,
        "page_size": page_size,
        "total_pages": pages,
    }

"""
Generic response helper functions.
"""

from typing import Any, Dict, List, Optional
from .models import DataResponse, PaginatedResponse


def success_response(message: str = "Operation successful", data: Dict[str, Any] = None) -> DataResponse:
    """Create a generic success response with optional data."""
    return DataResponse(success=True, message=message, data=data)


def error_response(message: str = "Operation failed", data: Dict[str, Any] = None) -> DataResponse:
    """Create a generic error response with optional data."""
    return DataResponse(success=False, message=message, data=data)


def paginated_response(
    items: List[Any],
    total: int,
    page: int = 1,
    page_size: int = 20,
    message: str = "Items retrieved successfully",
) -> PaginatedResponse:
    """Create a paginated success response."""
    return PaginatedResponse.ok(
        items=items, total=total, page=page, page_size=page_size, message=message
    )

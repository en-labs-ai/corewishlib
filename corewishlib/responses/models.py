"""
Standardized Pydantic API response models.
Use these as return types to keep all endpoints consistent.

The data-carrying models are generic, so the payload shows up fully typed in
the OpenAPI schema (and in editor autocompletion)::

    @router.get("/users/{user_id}", response_model=DataResponse[UserDTO])
    async def get_user(user_id: str) -> DataResponse[UserDTO]:
        return DataResponse.ok(user_dto)

    @router.get("/users", response_model=PaginatedResponse[UserDTO])
    async def list_users(...): ...

Used without a type parameter (``DataResponse``) they accept any payload,
exactly like previous versions.
"""

from datetime import datetime, timezone
from typing import Any, Generic, List, Optional, TypeVar

from pydantic import BaseModel, Field

T = TypeVar("T")


class BaseResponse(BaseModel):
    """Base for all API responses."""

    success: bool = Field(..., description="Operation success status")
    message: str = Field("", description="Human-readable message")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc),
        description="Response timestamp (UTC)",
    )

    @classmethod
    def create_success(cls, message: str = "Operation successful", **kwargs):
        return cls(success=True, message=message, **kwargs)

    @classmethod
    def create_error(cls, message: str = "Operation failed", **kwargs):
        return cls(success=False, message=message, **kwargs)


class DataResponse(BaseResponse, Generic[T]):
    """Response wrapping a single data object."""

    success: bool = True
    data: Optional[T] = Field(None, description="Response data payload")

    @classmethod
    def ok(cls, data: Any, message: str = "OK") -> "DataResponse[T]":
        return cls(data=data, message=message)


class ErrorResponse(BaseModel):
    """Standardized error response body (the shape ExceptionHandlerMiddleware returns)."""

    success: bool = Field(default=False)
    error_code: int = Field(..., description="Application error code")
    message: str = Field(..., description="Error summary")
    detail: Optional[Any] = Field(None, description="Detailed error information")
    path: Optional[str] = Field(None, description="Request path that caused error")
    request_id: Optional[str] = Field(None, description="Correlation id of the failed request")
    errors: Optional[List[Any]] = Field(None, description="Structured details, e.g. one entry per invalid field")
    timestamp: datetime = Field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


class ListResponse(BaseResponse, Generic[T]):
    """Response wrapping a list of items."""

    success: bool = True
    items: List[T] = Field(default_factory=list, description="List of items")
    total: int = Field(0, description="Total item count")

    @classmethod
    def ok(cls, items: List[Any], message: str = "OK") -> "ListResponse[T]":
        return cls(items=items, total=len(items), message=message)


class PaginatedResponse(BaseResponse, Generic[T]):
    """Response with pagination metadata."""

    success: bool = True
    items: List[T] = Field(default_factory=list, description="Current page items")
    total: int = Field(0, description="Total items across all pages")
    page: int = Field(1, description="Current page number")
    page_size: int = Field(20, description="Items per page")
    total_pages: int = Field(0, description="Total number of pages")

    @classmethod
    def ok(
        cls,
        items: List[Any],
        total: int,
        page: int = 1,
        page_size: int = 20,
        message: str = "OK",
    ) -> "PaginatedResponse[T]":
        total_pages = (total + page_size - 1) // page_size if page_size > 0 else 0
        return cls(
            items=items, total=total, page=page,
            page_size=page_size, total_pages=total_pages, message=message,
        )

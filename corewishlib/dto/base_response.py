"""
Base Response DTO for service-to-service communication.
Simple dict-based response wrapper for non-HTTP contexts.
"""

from dataclasses import dataclass, field
from typing import Optional, Dict, Any


@dataclass
class BaseResponseDTO:
    """Generic response DTO for inter-service communication."""

    success: bool = True
    message: str = ""
    data: Optional[Dict[str, Any]] = None
    error_code: Optional[int] = None
    error_detail: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        result = {"success": self.success, "message": self.message}
        if self.data is not None:
            result["data"] = self.data
        if self.error_code is not None:
            result["error_code"] = self.error_code
        if self.error_detail is not None:
            result["error_detail"] = self.error_detail
        return result

    @classmethod
    def ok(cls, message: str = "OK", data: Dict[str, Any] = None) -> "BaseResponseDTO":
        return cls(success=True, message=message, data=data)

    @classmethod
    def fail(cls, message: str = "Error", error_code: int = None, error_detail: str = None) -> "BaseResponseDTO":
        return cls(success=False, message=message, error_code=error_code, error_detail=error_detail)

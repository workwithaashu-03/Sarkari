# model/schema.py
# Standard generic API envelope and response schemas.

from __future__ import annotations

from typing import Any, Dict, Generic, List, Optional, TypeVar
from pydantic import BaseModel, Field

T = TypeVar("T")

class StandardResponse(BaseModel, Generic[T]):
    """Standard unified API response wrapper."""
    status: int = Field(200, description="HTTP status code")
    success: bool = Field(True, description="Success flag")
    message: str = Field("Success", description="Human-readable status message")
    data: Optional[T] = Field(None, description="Payload data")
    error: Optional[str] = Field(None, description="Error detail if failed")

class HealthResponse(BaseModel):
    """Health check payload."""
    status: str
    service: str
    version: str
    database: str
    gemini_configured: bool
    supported_exams_count: int

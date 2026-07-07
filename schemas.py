from datetime import datetime, timezone
from typing import Optional, Any
from pydantic import BaseModel, Field


class MembershipCreate(BaseModel):
    customer_id: int
    card_number: str = Field(..., min_length=1, max_length=50)


class MembershipData(BaseModel):
    id: int
    card_number: str
    customer_id: int

    class Config:
        from_attributes = True


class StandardResponse(BaseModel):

    success: bool
    status_code: int
    message: str
    error_code: Optional[str] = None
    data: Optional[Any] = None
    timestamp: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

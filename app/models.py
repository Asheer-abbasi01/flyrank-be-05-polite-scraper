# app/models.py
from datetime import datetime, timezone
from typing import Optional
from pydantic import BaseModel, Field, HttpUrl, ConfigDict


class Provenance(BaseModel):
    """Metadata tracking source origin and fetch timestamp."""
    source_url: HttpUrl
    fetched_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )


class Book(BaseModel):
    """Validated Book Schema matching assignment requirements."""
    model_config = ConfigDict(arbitrary_types_allowed=True)

    title: str = Field(..., min_length=1)
    price: float = Field(..., ge=0.0)
    availability: int = Field(..., ge=0)
    rating: int = Field(..., ge=1, le=5)
    category: str = Field(..., min_length=1)
    upc: str = Field(..., min_length=1)
    url: HttpUrl
    description: Optional[str] = None
    provenance: Provenance
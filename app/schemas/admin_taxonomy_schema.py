from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class TaxonomyCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=150)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Name must contain at least 2 characters")
        return cleaned


class TaxonomyUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=150)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Name must contain at least 2 characters")
        return cleaned


class TaxonomyItem(BaseModel):
    id: int
    name: str


class TaxonomyListResponse(BaseModel):
    total: int
    items: List[TaxonomyItem]


class TaxonomyResponse(BaseModel):
    message: str
    item: TaxonomyItem


class TaxonomyDeleteResponse(BaseModel):
    message: str
    id: int

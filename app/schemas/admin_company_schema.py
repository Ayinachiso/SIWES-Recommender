from typing import List, Optional

from pydantic import BaseModel, Field, field_validator


class CompanyCreateRequest(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    industry_id: int = Field(gt=0)
    city_id: Optional[int] = Field(default=None, gt=0)
    company_type: str = Field(min_length=2, max_length=100)
    description: Optional[str] = Field(default=None, max_length=5000)
    website_url: Optional[str] = Field(default=None, max_length=500)
    internship_roles: Optional[str] = Field(default=None, max_length=5000)
    source: Optional[str] = Field(default=None, max_length=500)
    verified: bool = False
    is_active: bool = True
    # Stipend info. pays_stipend defaults to False because most SIWES placements
    # are unpaid by tradition; admin can flip it on for the companies that pay.
    pays_stipend: bool = False
    stipend_amount_naira: Optional[int] = Field(default=None, ge=0, le=10_000_000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Company name must contain at least 2 characters")
        return cleaned


class CompanyUpdateRequest(BaseModel):
    name: Optional[str] = Field(default=None, min_length=2, max_length=200)
    industry_id: Optional[int] = Field(default=None, gt=0)
    city_id: Optional[int] = Field(default=None, gt=0)
    company_type: Optional[str] = Field(default=None, min_length=2, max_length=100)
    description: Optional[str] = Field(default=None, max_length=5000)
    website_url: Optional[str] = Field(default=None, max_length=500)
    internship_roles: Optional[str] = Field(default=None, max_length=5000)
    source: Optional[str] = Field(default=None, max_length=500)
    verified: Optional[bool] = None
    is_active: Optional[bool] = None
    pays_stipend: Optional[bool] = None
    stipend_amount_naira: Optional[int] = Field(default=None, ge=0, le=10_000_000)

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None

        cleaned = " ".join(value.strip().split())
        if len(cleaned) < 2:
            raise ValueError("Company name must contain at least 2 characters")

        return cleaned


class CompanyResponse(BaseModel):
    id: int
    name: str
    industry_id: int
    industry_name: str
    city_id: Optional[int]
    city_name: Optional[str]
    city_state: Optional[str]
    company_type: str
    description: Optional[str]
    website_url: Optional[str]
    internship_roles: Optional[str]
    source: Optional[str]
    verified: bool
    is_active: bool
    pays_stipend: bool
    stipend_amount_naira: Optional[int]


class CompanyCreateResponse(BaseModel):
    message: str
    company: CompanyResponse


class CompanyUpdateResponse(BaseModel):
    message: str
    company: CompanyResponse


class CompanyDeleteResponse(BaseModel):
    message: str
    company_id: int
    is_active: bool


class CompanyListResponse(BaseModel):
    total: int
    items: List[CompanyResponse]

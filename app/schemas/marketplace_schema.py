from typing import List, Optional

from pydantic import BaseModel


class MarketplaceCompanyItem(BaseModel):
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
    verified: bool
    is_active: bool
    # Stipend info , surfaced to students browsing the marketplace.
    pays_stipend: bool = False
    stipend_amount_naira: Optional[int] = None


class MarketplaceListResponse(BaseModel):
    total: int
    items: List[MarketplaceCompanyItem]

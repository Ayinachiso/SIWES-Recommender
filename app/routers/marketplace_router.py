from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.user import User
from app.schemas.marketplace_schema import MarketplaceListResponse
from app.services.auth_guard import get_current_user
from app.services.marketplace_service import list_marketplace_companies

router = APIRouter(prefix="/marketplace", tags=["Marketplace"])


@router.get("/companies", response_model=MarketplaceListResponse)
def list_companies(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
    department_id: Optional[int] = Query(default=None, gt=0),
    industry_id: Optional[int] = Query(default=None, gt=0),
    city_id: Optional[int] = Query(default=None, gt=0),
    company_type: Optional[str] = None,
    skill_id: Optional[int] = Query(default=None, gt=0),
    tool_id: Optional[int] = Query(default=None, gt=0),
    verified: Optional[bool] = None,
    is_active: Optional[bool] = None,
    pays_stipend: Optional[bool] = None,
    search: Optional[str] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    _ = current_user
    return list_marketplace_companies(
        db,
        department_id=department_id,
        industry_id=industry_id,
        city_id=city_id,
        company_type=company_type,
        skill_id=skill_id,
        tool_id=tool_id,
        verified=verified,
        is_active=is_active,
        pays_stipend=pays_stipend,
        search=search,
        skip=skip,
        limit=limit,
    )

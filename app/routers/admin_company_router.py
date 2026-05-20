from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.user import User
from app.schemas.admin_company_schema import (
    CompanyCreateRequest,
    CompanyCreateResponse,
    CompanyDeleteResponse,
    CompanyListResponse,
    CompanyResponse,
    CompanyUpdateRequest,
    CompanyUpdateResponse,
)
from app.services.admin_company_service import (
    create_company,
    get_company,
    list_companies,
    soft_delete_company,
    update_company,
)
from app.services.auth_guard import get_current_admin

router = APIRouter(prefix="/admin/companies", tags=["Admin Companies"])


@router.post("/", response_model=CompanyCreateResponse, status_code=status.HTTP_201_CREATED)
def create_company_endpoint(
    request: CompanyCreateRequest,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    company = create_company(db, request.model_dump())
    return {
        "message": "Company created successfully",
        "company": company,
    }


@router.get("/", response_model=CompanyListResponse)
def list_companies_endpoint(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
    industry_id: Optional[int] = Query(default=None, gt=0),
    city_id: Optional[int] = Query(default=None, gt=0),
    verified: Optional[bool] = None,
    is_active: Optional[bool] = None,
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
):
    _ = current_admin
    return list_companies(
        db,
        industry_id=industry_id,
        city_id=city_id,
        verified=verified,
        is_active=is_active,
        skip=skip,
        limit=limit,
    )


@router.get("/{company_id}", response_model=CompanyResponse)
def get_company_endpoint(
    company_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    return get_company(db, company_id)


@router.put("/{company_id}", response_model=CompanyUpdateResponse)
def update_company_endpoint(
    company_id: int,
    request: CompanyUpdateRequest,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    payload = request.model_dump(exclude_unset=True)
    company = update_company(db, company_id, payload)
    return {
        "message": "Company updated successfully",
        "company": company,
    }


@router.delete("/{company_id}", response_model=CompanyDeleteResponse)
def delete_company_endpoint(
    company_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    result = soft_delete_company(db, company_id)
    return {
        "message": "Company deactivated successfully",
        **result,
    }

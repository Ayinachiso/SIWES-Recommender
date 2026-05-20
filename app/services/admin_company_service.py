from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.city import City
from app.models.company import Company
from app.models.industry import Industry


def _get_industry_or_404(db: Session, industry_id: int) -> Industry:
    industry = db.query(Industry).filter(Industry.id == industry_id).first()
    if not industry:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Industry with ID {industry_id} not found",
        )

    return industry


def _get_city_or_404(db: Session, city_id: int) -> City:
    city = db.query(City).filter(City.id == city_id).first()
    if not city:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"City with ID {city_id} not found",
        )

    return city


def _get_company_or_404(db: Session, company_id: int) -> Company:
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company with ID {company_id} not found",
        )

    return company


def _to_company_response(db: Session, company: Company) -> dict:
    industry = db.query(Industry).filter(Industry.id == company.industry_id).first()
    city = None
    if company.city_id is not None:
        city = db.query(City).filter(City.id == company.city_id).first()

    return {
        "id": company.id,
        "name": company.name,
        "industry_id": company.industry_id,
        "industry_name": industry.name if industry else "Unknown",
        "city_id": company.city_id,
        "city_name": city.name if city else None,
        "city_state": city.state if city else None,
        "company_type": company.company_type,
        "description": company.description,
        "website_url": company.website_url,
        "internship_roles": company.internship_roles,
        "source": company.source,
        "verified": company.verified,
        "is_active": company.is_active,
        "pays_stipend": bool(company.pays_stipend),
        "stipend_amount_naira": company.stipend_amount_naira,
    }


def create_company(db: Session, payload: dict) -> dict:
    _get_industry_or_404(db, payload["industry_id"])

    city_id = payload.get("city_id")
    if city_id is not None:
        _get_city_or_404(db, city_id)

    company = Company(**payload)
    db.add(company)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A company with this name already exists or references are invalid",
        )

    db.refresh(company)
    return _to_company_response(db, company)


def get_company(db: Session, company_id: int) -> dict:
    company = _get_company_or_404(db, company_id)
    return _to_company_response(db, company)


def list_companies(
    db: Session,
    industry_id: int | None,
    city_id: int | None,
    verified: bool | None,
    is_active: bool | None,
    skip: int,
    limit: int,
) -> dict:
    query = db.query(Company)

    if industry_id is not None:
        query = query.filter(Company.industry_id == industry_id)

    if city_id is not None:
        query = query.filter(Company.city_id == city_id)

    if verified is not None:
        query = query.filter(Company.verified == verified)

    if is_active is not None:
        query = query.filter(Company.is_active == is_active)

    total = query.count()
    companies = query.order_by(Company.name).offset(skip).limit(limit).all()

    return {
        "total": total,
        "items": [_to_company_response(db, company) for company in companies],
    }


def update_company(db: Session, company_id: int, payload: dict) -> dict:
    company = _get_company_or_404(db, company_id)

    if "industry_id" in payload and payload["industry_id"] is not None:
        _get_industry_or_404(db, payload["industry_id"])

    if "city_id" in payload and payload["city_id"] is not None:
        _get_city_or_404(db, payload["city_id"])

    for field, value in payload.items():
        setattr(company, field, value)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to update company due to duplicate name or invalid references",
        )

    db.refresh(company)
    return _to_company_response(db, company)


def soft_delete_company(db: Session, company_id: int) -> dict:
    company = _get_company_or_404(db, company_id)
    company.is_active = False

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to delete company at this time",
        )

    return {
        "company_id": company.id,
        "is_active": company.is_active,
    }

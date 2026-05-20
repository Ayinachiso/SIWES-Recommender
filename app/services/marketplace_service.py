from sqlalchemy.orm import Session

from app.models.city import City
from app.models.company import Company
from app.models.company_department import CompanyDepartment
from app.models.company_skill import CompanySkill
from app.models.company_tool import CompanyTool
from app.models.industry import Industry


def list_marketplace_companies(
    db: Session,
    department_id: int | None,
    industry_id: int | None,
    city_id: int | None,
    company_type: str | None,
    skill_id: int | None,
    tool_id: int | None,
    verified: bool | None,
    is_active: bool | None,
    pays_stipend: bool | None,
    search: str | None,
    skip: int,
    limit: int,
) -> dict:
    query = db.query(Company)

    if is_active is None:
        query = query.filter(Company.is_active.is_(True))
    else:
        query = query.filter(Company.is_active == is_active)

    if industry_id is not None:
        query = query.filter(Company.industry_id == industry_id)

    if city_id is not None:
        query = query.filter(Company.city_id == city_id)

    if verified is not None:
        query = query.filter(Company.verified == verified)

    if pays_stipend is not None:
        query = query.filter(Company.pays_stipend == pays_stipend)

    if company_type:
        query = query.filter(Company.company_type.ilike(f"%{company_type}%"))

    if search:
        query = query.filter(
            (Company.name.ilike(f"%{search}%"))
            | (Company.description.ilike(f"%{search}%"))
            | (Company.internship_roles.ilike(f"%{search}%"))
        )

    if department_id is not None:
        query = query.join(
            CompanyDepartment,
            CompanyDepartment.company_id == Company.id,
        ).filter(CompanyDepartment.department_id == department_id)

    if skill_id is not None:
        query = query.join(
            CompanySkill,
            CompanySkill.company_id == Company.id,
        ).filter(CompanySkill.skill_id == skill_id)

    if tool_id is not None:
        query = query.join(
            CompanyTool,
            CompanyTool.company_id == Company.id,
        ).filter(CompanyTool.tool_id == tool_id)

    total = query.distinct().count()
    companies = query.order_by(Company.name).offset(skip).limit(limit).all()

    industry_ids = {company.industry_id for company in companies}
    city_ids = {company.city_id for company in companies if company.city_id is not None}

    industries = db.query(Industry).filter(Industry.id.in_(industry_ids)).all()
    cities = db.query(City).filter(City.id.in_(city_ids)).all()

    industry_lookup = {industry.id: industry.name for industry in industries}
    city_lookup = {city.id: city for city in cities}

    items = []
    for company in companies:
        city = city_lookup.get(company.city_id) if company.city_id else None
        items.append(
            {
                "id": company.id,
                "name": company.name,
                "industry_id": company.industry_id,
                "industry_name": industry_lookup.get(company.industry_id, "Unknown"),
                "city_id": company.city_id,
                "city_name": city.name if city else None,
                "city_state": city.state if city else None,
                "company_type": company.company_type,
                "description": company.description,
                "website_url": company.website_url,
                "internship_roles": company.internship_roles,
                "verified": company.verified,
                "is_active": company.is_active,
                "pays_stipend": bool(company.pays_stipend),
                "stipend_amount_naira": company.stipend_amount_naira,
            }
        )

    return {
        "total": total,
        "items": items,
    }

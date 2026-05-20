from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.schemas.reference_schema import (
    CityListResponse,
    DepartmentListResponse,
    IndustryListResponse,
    SkillListResponse,
    ToolListResponse,
)
from app.services.reference_service import (
    list_cities,
    list_departments,
    list_industries,
    list_skills,
    list_tools,
)

router = APIRouter(prefix="/reference", tags=["Reference"])


@router.get("/departments", response_model=DepartmentListResponse)
def get_departments(db: Session = Depends(get_db)):
    return list_departments(db)


@router.get("/industries", response_model=IndustryListResponse)
def get_industries(db: Session = Depends(get_db)):
    return list_industries(db)


@router.get("/skills", response_model=SkillListResponse)
def get_skills(db: Session = Depends(get_db)):
    return list_skills(db)


@router.get("/tools", response_model=ToolListResponse)
def get_tools(db: Session = Depends(get_db)):
    return list_tools(db)


@router.get("/cities", response_model=CityListResponse)
def get_cities(db: Session = Depends(get_db)):
    return list_cities(db)

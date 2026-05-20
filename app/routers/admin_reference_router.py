from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.user import User
from app.schemas.admin_reference_schema import (
    CityCreateRequest,
    CityDeleteResponse,
    CityListResponse,
    CityResponse,
    CityUpdateRequest,
    DepartmentCreateRequest,
    DepartmentDeleteResponse,
    DepartmentListResponse,
    DepartmentResponse,
    DepartmentUpdateRequest,
)
from app.services.admin_reference_service import (
    create_city,
    create_department,
    delete_city,
    delete_department,
    list_cities,
    list_departments,
    update_city,
    update_department,
)
from app.services.auth_guard import get_current_admin

router = APIRouter(prefix="/admin/reference", tags=["Admin Reference"])


@router.get("/departments", response_model=DepartmentListResponse)
def list_departments_endpoint(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    return list_departments(db)


@router.post("/departments", response_model=DepartmentResponse, status_code=status.HTTP_201_CREATED)
def create_department_endpoint(
    request: DepartmentCreateRequest,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    item = create_department(db, request.name, request.college)
    return {
        "message": "Department created successfully",
        "item": item,
    }


@router.put("/departments/{department_id}", response_model=DepartmentResponse)
def update_department_endpoint(
    department_id: int,
    request: DepartmentUpdateRequest,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    item = update_department(db, department_id, request.name, request.college)
    return {
        "message": "Department updated successfully",
        "item": item,
    }


@router.delete("/departments/{department_id}", response_model=DepartmentDeleteResponse)
def delete_department_endpoint(
    department_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    result = delete_department(db, department_id)
    return {
        "message": "Department deleted successfully",
        **result,
    }


@router.get("/cities", response_model=CityListResponse)
def list_cities_endpoint(
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    return list_cities(db)


@router.post("/cities", response_model=CityResponse, status_code=status.HTTP_201_CREATED)
def create_city_endpoint(
    request: CityCreateRequest,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    item = create_city(db, request.name, request.state)
    return {
        "message": "City created successfully",
        "item": item,
    }


@router.put("/cities/{city_id}", response_model=CityResponse)
def update_city_endpoint(
    city_id: int,
    request: CityUpdateRequest,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    item = update_city(db, city_id, request.name, request.state)
    return {
        "message": "City updated successfully",
        "item": item,
    }


@router.delete("/cities/{city_id}", response_model=CityDeleteResponse)
def delete_city_endpoint(
    city_id: int,
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    result = delete_city(db, city_id)
    return {
        "message": "City deleted successfully",
        **result,
    }

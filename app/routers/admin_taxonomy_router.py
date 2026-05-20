from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.user import User
from app.schemas.admin_taxonomy_schema import (
    TaxonomyCreateRequest,
    TaxonomyDeleteResponse,
    TaxonomyListResponse,
    TaxonomyResponse,
    TaxonomyUpdateRequest,
)
from app.services.admin_taxonomy_service import (
    create_item,
    delete_item,
    list_items,
    update_item,
)
from app.services.auth_guard import get_current_admin

router = APIRouter(prefix="/admin/taxonomy", tags=["Admin Taxonomy"])


@router.get("/{resource}", response_model=TaxonomyListResponse)
def list_taxonomy(
    resource: str = Path(..., pattern="^(industries|skills|tools)$"),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    return list_items(db, resource)


@router.post("/{resource}", response_model=TaxonomyResponse, status_code=status.HTTP_201_CREATED)
def create_taxonomy(
    request: TaxonomyCreateRequest,
    resource: str = Path(..., pattern="^(industries|skills|tools)$"),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    item = create_item(db, resource, request.name)
    return {
        "message": "Created successfully",
        "item": item,
    }


@router.put("/{resource}/{item_id}", response_model=TaxonomyResponse)
def update_taxonomy(
    request: TaxonomyUpdateRequest,
    item_id: int,
    resource: str = Path(..., pattern="^(industries|skills|tools)$"),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    payload = request.model_dump(exclude_unset=True)
    item = update_item(db, resource, item_id, payload.get("name"))
    return {
        "message": "Updated successfully",
        "item": item,
    }


@router.delete("/{resource}/{item_id}", response_model=TaxonomyDeleteResponse)
def delete_taxonomy(
    item_id: int,
    resource: str = Path(..., pattern="^(industries|skills|tools)$"),
    db: Session = Depends(get_db),
    current_admin: User = Depends(get_current_admin),
):
    _ = current_admin
    result = delete_item(db, resource, item_id)
    return {
        "message": "Deleted successfully",
        **result,
    }

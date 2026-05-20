from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.industry import Industry
from app.models.skill import Skill
from app.models.tool import Tool


MODEL_MAP = {
    "industries": Industry,
    "skills": Skill,
    "tools": Tool,
}


def _get_model(resource: str):
    model = MODEL_MAP.get(resource)
    if model is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Unknown taxonomy resource",
        )
    return model


def list_items(db: Session, resource: str) -> dict:
    model = _get_model(resource)
    items = db.query(model).order_by(model.name).all()
    return {
        "total": len(items),
        "items": [{"id": item.id, "name": item.name} for item in items],
    }


def create_item(db: Session, resource: str, name: str) -> dict:
    model = _get_model(resource)
    existing = db.query(model).filter(model.name == name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"{resource[:-1].title()} already exists",
        )

    item = model(name=name)
    db.add(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to create taxonomy item",
        )

    db.refresh(item)
    return {"id": item.id, "name": item.name}


def update_item(db: Session, resource: str, item_id: int, name: str) -> dict:
    model = _get_model(resource)
    item = db.query(model).filter(model.id == item_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{resource[:-1].title()} not found",
        )

    if name:
        item.name = name

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to update taxonomy item",
        )

    db.refresh(item)
    return {"id": item.id, "name": item.name}


def delete_item(db: Session, resource: str, item_id: int) -> dict:
    model = _get_model(resource)
    item = db.query(model).filter(model.id == item_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"{resource[:-1].title()} not found",
        )

    db.delete(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to delete taxonomy item",
        )

    return {"id": item_id}

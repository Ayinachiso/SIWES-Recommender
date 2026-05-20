from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.city import City
from app.models.department import Department


def list_departments(db: Session) -> dict:
    items = db.query(Department).order_by(Department.name).all()
    return {
        "total": len(items),
        "items": [
            {"id": item.id, "name": item.name, "college": item.college}
            for item in items
        ],
    }


def list_cities(db: Session) -> dict:
    items = db.query(City).order_by(City.state, City.name).all()
    return {
        "total": len(items),
        "items": [
            {"id": item.id, "name": item.name, "state": item.state}
            for item in items
        ],
    }


def create_department(db: Session, name: str, college: str) -> dict:
    existing = db.query(Department).filter(Department.name == name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Department already exists",
        )

    item = Department(name=name, college=college)
    db.add(item)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to create department",
        )

    db.refresh(item)
    return {"id": item.id, "name": item.name, "college": item.college}


def update_department(db: Session, department_id: int, name: str | None, college: str | None) -> dict:
    item = db.query(Department).filter(Department.id == department_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Department not found",
        )

    if name is not None:
        item.name = name
    if college is not None:
        item.college = college

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to update department",
        )

    db.refresh(item)
    return {"id": item.id, "name": item.name, "college": item.college}


def delete_department(db: Session, department_id: int) -> dict:
    item = db.query(Department).filter(Department.id == department_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Department not found",
        )

    db.delete(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to delete department",
        )

    return {"id": department_id}


def create_city(db: Session, name: str, state: str) -> dict:
    existing = db.query(City).filter(City.name == name, City.state == state).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="City already exists",
        )

    item = City(name=name, state=state)
    db.add(item)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to create city",
        )

    db.refresh(item)
    return {"id": item.id, "name": item.name, "state": item.state}


def update_city(db: Session, city_id: int, name: str | None, state: str | None) -> dict:
    item = db.query(City).filter(City.id == city_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="City not found",
        )

    if name is not None:
        item.name = name
    if state is not None:
        item.state = state

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Unable to update city",
        )

    db.refresh(item)
    return {"id": item.id, "name": item.name, "state": item.state}


def delete_city(db: Session, city_id: int) -> dict:
    item = db.query(City).filter(City.id == city_id).first()
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="City not found",
        )

    db.delete(item)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to delete city",
        )

    return {"id": city_id}

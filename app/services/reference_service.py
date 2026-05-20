from sqlalchemy.orm import Session

from app.models.city import City
from app.models.department import Department
from app.models.industry import Industry
from app.models.skill import Skill
from app.models.tool import Tool


def list_departments(db: Session) -> dict:
    items = db.query(Department).order_by(Department.name).all()
    return {
        "total": len(items),
        "items": [
            {"id": item.id, "name": item.name, "college": item.college} for item in items
        ],
    }


def list_industries(db: Session) -> dict:
    items = db.query(Industry).order_by(Industry.name).all()
    return {
        "total": len(items),
        "items": [{"id": item.id, "name": item.name} for item in items],
    }


def list_skills(db: Session) -> dict:
    items = db.query(Skill).order_by(Skill.name).all()
    return {
        "total": len(items),
        "items": [{"id": item.id, "name": item.name} for item in items],
    }


def list_tools(db: Session) -> dict:
    items = db.query(Tool).order_by(Tool.name).all()
    return {
        "total": len(items),
        "items": [{"id": item.id, "name": item.name} for item in items],
    }


def list_cities(db: Session) -> dict:
    items = db.query(City).order_by(City.state, City.name).all()
    return {
        "total": len(items),
        "items": [
            {"id": item.id, "name": item.name, "state": item.state} for item in items
        ],
    }

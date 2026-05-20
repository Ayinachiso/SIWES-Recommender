from sqlalchemy import Column, Integer, Float, ForeignKey
from app.database.db import Base

class DepartmentIndustryMap(Base):
    __tablename__ = "department_industry_map"

    department_id = Column(Integer, ForeignKey("departments.id"), primary_key=True)
    industry_id = Column(Integer, ForeignKey("industries.id"), primary_key=True)
    relevance_weight = Column(Float, nullable=False)
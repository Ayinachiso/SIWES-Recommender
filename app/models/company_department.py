from sqlalchemy import Column, Integer, ForeignKey
from app.database.db import Base

class CompanyDepartment(Base):
    __tablename__ = "company_departments"

    company_id = Column(Integer, ForeignKey("companies.id"), primary_key=True)
    department_id = Column(Integer, ForeignKey("departments.id"), primary_key=True)
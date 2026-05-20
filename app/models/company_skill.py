from sqlalchemy import Column, Integer, ForeignKey
from app.database.db import Base

class CompanySkill(Base):
    __tablename__ = "company_skills"

    company_id = Column(Integer, ForeignKey("companies.id"), primary_key=True)
    skill_id = Column(Integer, ForeignKey("skills.id"), primary_key=True)
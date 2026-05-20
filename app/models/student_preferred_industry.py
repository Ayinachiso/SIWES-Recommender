from sqlalchemy import Column, Integer, ForeignKey
from app.database.db import Base

class StudentPreferredIndustry(Base):
    __tablename__ = "student_preferred_industries"

    student_id = Column(Integer, ForeignKey("students.id"), primary_key=True)
    industry_id = Column(Integer, ForeignKey("industries.id"), primary_key=True)
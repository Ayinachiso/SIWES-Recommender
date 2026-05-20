from sqlalchemy import Column, Integer, ForeignKey
from app.database.db import Base

class StudentSkill(Base):
    __tablename__ = "student_skills"

    student_id = Column(Integer, ForeignKey("students.id"), primary_key=True)
    skill_id = Column(Integer, ForeignKey("skills.id"), primary_key=True)
from sqlalchemy import Column, Integer, Text, ForeignKey
from app.database.db import Base

class StudentFreeTextSkill(Base):
    __tablename__ = "student_free_text_skills"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    # Now holds an essay-style description, not a short tag. Text is
    # unbounded in PostgreSQL so a paragraph or two fits comfortably.
    skill_text = Column(Text, nullable=False)

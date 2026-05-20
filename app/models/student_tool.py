from sqlalchemy import Column, Integer, ForeignKey
from app.database.db import Base

class StudentTool(Base):
    __tablename__ = "student_tools"

    student_id = Column(Integer, ForeignKey("students.id"), primary_key=True)
    tool_id = Column(Integer, ForeignKey("tools.id"), primary_key=True)
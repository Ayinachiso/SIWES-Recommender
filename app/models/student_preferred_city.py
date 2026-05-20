from sqlalchemy import Column, Integer, ForeignKey
from app.database.db import Base

class StudentPreferredCity(Base):
    __tablename__ = "student_preferred_cities"

    student_id = Column(Integer, ForeignKey("students.id"), primary_key=True)
    city_id = Column(Integer, ForeignKey("cities.id"), primary_key=True)
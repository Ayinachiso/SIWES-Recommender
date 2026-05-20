from sqlalchemy import Column, Integer, String, ForeignKey
from app.database.db import Base

class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), unique=True)

    matric_no = Column(String(50), unique=True)

    department_id = Column(Integer, ForeignKey("departments.id"))

    level = Column(String(20))
from sqlalchemy import Column, Integer, String
from app.database.db import Base

class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), unique=True, nullable=False)
    college = Column(String(10), nullable=False)
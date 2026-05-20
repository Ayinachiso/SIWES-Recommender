from sqlalchemy import Column, Integer, ForeignKey
from app.database.db import Base

class CompanyTool(Base):
    __tablename__ = "company_tools"

    company_id = Column(Integer, ForeignKey("companies.id"), primary_key=True)
    tool_id = Column(Integer, ForeignKey("tools.id"), primary_key=True)
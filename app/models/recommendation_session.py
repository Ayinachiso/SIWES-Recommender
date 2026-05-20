from sqlalchemy import Column, Integer, String, ForeignKey
from app.database.db import Base

class RecommendationSession(Base):
    __tablename__ = "recommendation_sessions"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)
    recommendation_strategy = Column(String(50), nullable=False)
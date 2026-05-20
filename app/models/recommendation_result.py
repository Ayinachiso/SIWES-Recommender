from sqlalchemy import Column, Integer, Float, ForeignKey
from app.database.db import Base

class RecommendationResult(Base):
    __tablename__ = "recommendation_results"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("recommendation_sessions.id"), nullable=False)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)
    rank_position = Column(Integer, nullable=False)
    similarity_score = Column(Float, nullable=False)
    ml_score = Column(Float, nullable=False)
    industry_score = Column(Float, nullable=False)
    location_score = Column(Float, nullable=False)
    final_score = Column(Float, nullable=False)
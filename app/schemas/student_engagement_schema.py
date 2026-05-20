from typing import List, Optional

from pydantic import BaseModel, Field


class AddBookmarkRequest(BaseModel):
    company_id: int = Field(gt=0)


class BookmarkCompanyItem(BaseModel):
    id: int
    name: str
    industry_name: str
    city_name: Optional[str]
    city_state: Optional[str]
    company_type: str
    verified: bool
    is_active: bool


class BookmarkResponse(BaseModel):
    message: str
    company_id: int
    already_bookmarked: bool


class BookmarkListResponse(BaseModel):
    total: int
    items: List[BookmarkCompanyItem]


class RecommendationSessionItem(BaseModel):
    session_id: int
    recommendation_strategy: str
    result_count: int


class RecommendationHistoryResponse(BaseModel):
    total_sessions: int
    sessions: List[RecommendationSessionItem]


class RecommendationResultItem(BaseModel):
    company_id: int
    company_name: str
    rank_position: int
    similarity_score: float
    ml_score: float
    industry_score: float
    location_score: float
    final_score: float
    highlights: List[str]


class RecommendationSessionDetailsResponse(BaseModel):
    session_id: int
    recommendation_strategy: str
    total_results: int
    results: List[RecommendationResultItem]

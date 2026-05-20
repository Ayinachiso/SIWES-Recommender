"""
Pydantic shapes for the dashboard summary endpoint.

The dashboard pulls a single aggregate payload on mount so the landing
page is responsive even if the user has slow connectivity. This module
defines the response shape.
"""

from typing import List, Optional

from pydantic import BaseModel


class ProfileCompleteness(BaseModel):
    """How complete the calling student's profile is.

    `missing` is a list of one-line tips ("Add at least 3 skills"). The
    UI renders these as a checklist next to a progress bar.
    """

    has_profile: bool
    department_name: Optional[str] = None
    level: Optional[str] = None
    skill_count: int = 0
    tool_count: int = 0
    preferred_industry_count: int = 0
    preferred_city_count: int = 0
    free_text_skill_count: int = 0
    completeness_percent: int = 0      # 0..100
    missing: List[str] = []


class LatestRecommendationCompany(BaseModel):
    """Compact company info for the dashboard's "last run" snapshot."""

    company_id: int
    company_name: str
    industry_name: str
    city_name: Optional[str] = None
    final_score: float
    rank_position: int


class LatestRecommendationSnapshot(BaseModel):
    """The most recent recommendation session the student has run."""

    session_id: int
    recommendation_strategy: str
    top_companies: List[LatestRecommendationCompany]


class QuickStats(BaseModel):
    """Numbers the dashboard shows in small stat tiles."""

    marketplace_company_count: int
    bookmark_count: int
    history_session_count: int


class AdminStats(BaseModel):
    """Only populated when the calling user is an admin."""

    historical_placement_count: int
    model_chosen_name: Optional[str] = None
    model_trained_at: Optional[str] = None
    model_f1: Optional[float] = None


class DashboardSummaryResponse(BaseModel):
    """Everything the dashboard needs on mount."""

    user_full_name: str
    role: str
    profile: ProfileCompleteness
    latest_recommendation: Optional[LatestRecommendationSnapshot] = None
    quick_stats: QuickStats
    admin_stats: Optional[AdminStats] = None

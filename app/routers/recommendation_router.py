"""
Recommendation endpoints.

Mounted at /students/recommendations. Two POST endpoints:

  POST /students/recommendations/generate
      Build (and persist) a fresh recommendation session for the calling
      student. This is the main user-facing flow.

  POST /students/recommendations/compare
      Run all three strategies (hybrid, content-only, ml-only) over the
      same student and return them side-by-side. No persistence , purely
      a read-only analytic view. Used by the strategy-comparison panel
      on the recommendations page.

History-list and session-details endpoints live in student_engagement_router
because they share that router's prefix and concerns.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.user import User
from app.schemas.recommendation_schema import (
    GenerateRecommendationRequest,
    GenerateRecommendationResponse,
    StrategyComparisonResponse,
)
from app.services.auth_guard import get_current_user
from app.services.recommendation_service import (
    compare_strategies,
    generate_recommendations,
)


router = APIRouter(prefix="/students/recommendations", tags=["Recommendations"])


@router.post("/generate", response_model=GenerateRecommendationResponse)
def generate_recommendation_endpoint(
    request: GenerateRecommendationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Build a fresh recommendation session for the calling student."""
    return generate_recommendations(
        db=db,
        user_id=current_user.id,
        strategy=request.strategy,
        top_k=request.top_k,
        strict_location=request.strict_location,
        use_ml_model=request.use_ml_model,
        min_score_threshold=request.min_score_threshold,
    )


@router.post("/compare", response_model=StrategyComparisonResponse)
def compare_strategies_endpoint(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Return all three strategies' top-5 side-by-side for this student."""
    return compare_strategies(db=db, user_id=current_user.id)

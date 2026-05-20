"""
Dashboard summary endpoint.

The frontend hits this on the dashboard mount so the page renders in one
network round-trip rather than the four it would otherwise need.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.user import User
from app.schemas.dashboard_schema import DashboardSummaryResponse
from app.services.auth_guard import get_current_user
from app.services.dashboard_service import build_dashboard_summary


router = APIRouter(prefix="/students", tags=["Students"])


@router.get("/dashboard-summary", response_model=DashboardSummaryResponse)
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Aggregate everything the dashboard renders on mount."""
    return build_dashboard_summary(db, current_user)

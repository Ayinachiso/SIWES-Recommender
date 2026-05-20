from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database.db import get_db
from app.models.user import User
from app.schemas.student_engagement_schema import (
    AddBookmarkRequest,
    BookmarkListResponse,
    BookmarkResponse,
    RecommendationHistoryResponse,
    RecommendationSessionDetailsResponse,
)
from app.services.auth_guard import get_current_user
from app.services.student_engagement_service import (
    add_bookmark,
    get_recommendation_session_details,
    list_bookmarks,
    list_recommendation_history,
    remove_bookmark,
)

router = APIRouter(prefix="/students", tags=["Students"])


@router.post("/bookmarks", response_model=BookmarkResponse)
def add_student_bookmark(
    request: AddBookmarkRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = add_bookmark(db, current_user.id, request.company_id)
    return {
        "message": "Bookmark processed successfully",
        **result,
    }


@router.delete("/bookmarks/{company_id}", response_model=BookmarkResponse)
def delete_student_bookmark(
    company_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    result = remove_bookmark(db, current_user.id, company_id)
    return {
        "message": "Bookmark removed successfully",
        "already_bookmarked": False,
        **result,
    }


@router.get("/bookmarks", response_model=BookmarkListResponse)
def get_student_bookmarks(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_bookmarks(db, current_user.id)


@router.get("/recommendations/history", response_model=RecommendationHistoryResponse)
def get_recommendation_history(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return list_recommendation_history(db, current_user.id)


@router.get(
    "/recommendations/history/{session_id}",
    response_model=RecommendationSessionDetailsResponse,
)
def get_recommendation_history_session(
    session_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_recommendation_session_details(db, current_user.id, session_id)

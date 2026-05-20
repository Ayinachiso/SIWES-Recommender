from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.bookmark import Bookmark
from app.models.city import City
from app.models.company import Company
from app.models.industry import Industry
from app.models.recommendation_result import RecommendationResult
from app.models.recommendation_session import RecommendationSession
from app.models.student import Student


def _build_highlights(
    similarity_score: float,
    ml_score: float,
    industry_score: float,
    location_score: float,
) -> list[str]:
    highlights: list[str] = []

    if similarity_score >= 0.6:
        highlights.append("Strong content similarity with company requirements")
    elif similarity_score >= 0.3:
        highlights.append("Moderate content similarity with company requirements")

    if ml_score >= 0.6:
        highlights.append("High suitability predicted by ML score")
    elif ml_score >= 0.4:
        highlights.append("Moderate suitability predicted by ML score")

    if industry_score >= 0.8:
        highlights.append("Industry strongly aligns with your profile")
    elif industry_score >= 0.4:
        highlights.append("Industry has partial relevance to your profile")

    if location_score >= 1.0:
        highlights.append("Company is in your preferred city")
    elif location_score >= 0.5:
        highlights.append("Company location has moderate alignment")

    if not highlights:
        highlights.append("General compatibility score from hybrid recommendation model")

    return highlights


def _get_student_by_user_id(db: Session, user_id: int) -> Student:
    student = db.query(Student).filter(Student.user_id == user_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found for this account",
        )

    return student


def _get_company_or_404(db: Session, company_id: int) -> Company:
    company = db.query(Company).filter(Company.id == company_id).first()
    if not company:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Company with ID {company_id} not found",
        )

    return company


def add_bookmark(db: Session, user_id: int, company_id: int) -> dict:
    student = _get_student_by_user_id(db, user_id)
    _get_company_or_404(db, company_id)

    existing = db.query(Bookmark).filter(
        Bookmark.student_id == student.id,
        Bookmark.company_id == company_id,
    ).first()

    if existing:
        return {
            "company_id": company_id,
            "already_bookmarked": True,
        }

    db.add(Bookmark(student_id=student.id, company_id=company_id))

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to add bookmark due to invalid references or duplicate entry",
        )

    return {
        "company_id": company_id,
        "already_bookmarked": False,
    }


def remove_bookmark(db: Session, user_id: int, company_id: int) -> dict:
    student = _get_student_by_user_id(db, user_id)

    bookmark = db.query(Bookmark).filter(
        Bookmark.student_id == student.id,
        Bookmark.company_id == company_id,
    ).first()

    if not bookmark:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Bookmark not found for this company",
        )

    db.delete(bookmark)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unable to remove bookmark at this time",
        )

    return {"company_id": company_id}


def list_bookmarks(db: Session, user_id: int) -> dict:
    student = _get_student_by_user_id(db, user_id)

    rows = db.query(Company).join(
        Bookmark,
        Bookmark.company_id == Company.id,
    ).filter(
        Bookmark.student_id == student.id
    ).order_by(Company.name).all()

    items = []
    for company in rows:
        industry = db.query(Industry).filter(Industry.id == company.industry_id).first()
        city = None
        if company.city_id is not None:
            city = db.query(City).filter(City.id == company.city_id).first()

        items.append(
            {
                "id": company.id,
                "name": company.name,
                "industry_name": industry.name if industry else "Unknown",
                "city_name": city.name if city else None,
                "city_state": city.state if city else None,
                "company_type": company.company_type,
                "verified": company.verified,
                "is_active": company.is_active,
            }
        )

    return {
        "total": len(items),
        "items": items,
    }


def list_recommendation_history(db: Session, user_id: int) -> dict:
    student = _get_student_by_user_id(db, user_id)

    sessions = db.query(RecommendationSession).filter(
        RecommendationSession.student_id == student.id
    ).order_by(RecommendationSession.id.desc()).all()

    session_items = []
    for session in sessions:
        result_count = db.query(RecommendationResult).filter(
            RecommendationResult.session_id == session.id
        ).count()

        session_items.append(
            {
                "session_id": session.id,
                "recommendation_strategy": session.recommendation_strategy,
                "result_count": result_count,
            }
        )

    return {
        "total_sessions": len(session_items),
        "sessions": session_items,
    }


def get_recommendation_session_details(db: Session, user_id: int, session_id: int) -> dict:
    student = _get_student_by_user_id(db, user_id)

    session = db.query(RecommendationSession).filter(
        RecommendationSession.id == session_id,
        RecommendationSession.student_id == student.id,
    ).first()

    if not session:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Recommendation session not found for this student",
        )

    results = db.query(RecommendationResult, Company).join(
        Company,
        Company.id == RecommendationResult.company_id,
    ).filter(
        RecommendationResult.session_id == session.id
    ).order_by(RecommendationResult.rank_position).all()

    items = []
    for result, company in results:
        highlights = _build_highlights(
            similarity_score=result.similarity_score,
            ml_score=result.ml_score,
            industry_score=result.industry_score,
            location_score=result.location_score,
        )

        items.append(
            {
                "company_id": company.id,
                "company_name": company.name,
                "rank_position": result.rank_position,
                "similarity_score": result.similarity_score,
                "ml_score": result.ml_score,
                "industry_score": result.industry_score,
                "location_score": result.location_score,
                "final_score": result.final_score,
                "highlights": highlights,
            }
        )

    return {
        "session_id": session.id,
        "recommendation_strategy": session.recommendation_strategy,
        "total_results": len(items),
        "results": items,
    }

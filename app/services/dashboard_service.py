"""
Dashboard summary service.

Aggregates everything the landing page needs in a single DB-friendly call:
profile completeness, the most recent recommendation session (if any),
quick stats, and admin-only model stats.
"""

import json
from pathlib import Path
from typing import Optional

from sqlalchemy.orm import Session

from app.config.settings import RECOMMENDATION_MODEL_PATH
from app.models.bookmark import Bookmark
from app.models.company import Company
from app.models.department import Department
from app.models.historical_placement import HistoricalPlacement
from app.models.industry import Industry
from app.models.recommendation_result import RecommendationResult
from app.models.recommendation_session import RecommendationSession
from app.models.student import Student
from app.models.student_free_text_skill import StudentFreeTextSkill
from app.models.student_preferred_city import StudentPreferredCity
from app.models.student_preferred_industry import StudentPreferredIndustry
from app.models.student_skill import StudentSkill
from app.models.student_tool import StudentTool
from app.models.user import User


# Profile completeness is weighted: department + level cover the basics
# (50% combined), skills/tools/preferences fill out the personalisation
# (50% combined). The weights are tunable here.
_PROFILE_WEIGHTS = {
    "department": 20,
    "level":      10,
    "skills":     20,   # 3+ skills counts as fully present
    "tools":      15,
    "industries": 15,
    "cities":     10,
    "free_text":  10,
}


def _percent_complete(parts: dict) -> int:
    """Translate a dict of bool/score components to a 0-100 percentage."""
    total = sum(_PROFILE_WEIGHTS.values())
    earned = 0
    for key, scored in parts.items():
        weight = _PROFILE_WEIGHTS.get(key, 0)
        if scored is True:
            earned += weight
        elif isinstance(scored, (int, float)):
            earned += int(weight * max(0.0, min(1.0, float(scored))))
    return int(round(100 * earned / total))


def _profile_completeness(db: Session, user_id: int) -> dict:
    """Build the ProfileCompleteness payload."""
    student = db.query(Student).filter(Student.user_id == user_id).first()
    if not student:
        return {
            "has_profile": False,
            "department_name": None,
            "level": None,
            "skill_count": 0,
            "tool_count": 0,
            "preferred_industry_count": 0,
            "preferred_city_count": 0,
            "free_text_skill_count": 0,
            "completeness_percent": 0,
            "missing": [
                "Create your student profile (department, matric, level)",
                "Pick at least 3 skills you already have",
                "Pick at least 2 tools or technologies you use",
                "Add 1-2 preferred industries",
                "Add 1-2 preferred cities",
            ],
        }

    dept = db.query(Department).filter(Department.id == student.department_id).first()
    skill_count = db.query(StudentSkill).filter(StudentSkill.student_id == student.id).count()
    tool_count  = db.query(StudentTool).filter(StudentTool.student_id == student.id).count()
    ind_count   = db.query(StudentPreferredIndustry).filter(
        StudentPreferredIndustry.student_id == student.id
    ).count()
    city_count  = db.query(StudentPreferredCity).filter(
        StudentPreferredCity.student_id == student.id
    ).count()
    free_count  = db.query(StudentFreeTextSkill).filter(
        StudentFreeTextSkill.student_id == student.id
    ).count()

    parts = {
        "department": True,
        "level":      bool(student.level),
        # Each "scored" check returns 0..1 , 3+ skills hits the cap.
        "skills":     min(1.0, skill_count / 3),
        "tools":      min(1.0, tool_count / 2),
        "industries": min(1.0, ind_count / 1),
        "cities":     min(1.0, city_count / 1),
        "free_text":  min(1.0, free_count / 1),
    }
    percent = _percent_complete(parts)

    missing = []
    if skill_count < 3:
        missing.append(f"Add at least {3 - skill_count} more skill"
                       + ("s" if (3 - skill_count) != 1 else ""))
    if tool_count < 2:
        missing.append(f"Add at least {2 - tool_count} more tool"
                       + ("s" if (2 - tool_count) != 1 else ""))
    if ind_count < 1:
        missing.append("Pick at least one preferred industry")
    if city_count < 1:
        missing.append("Pick at least one preferred city")
    if free_count < 1:
        missing.append("Add a free-text skill or two (your own words)")
    if not student.level:
        missing.append("Set your academic level (e.g. 400)")

    return {
        "has_profile": True,
        "department_name": dept.name if dept else None,
        "level": student.level,
        "skill_count": skill_count,
        "tool_count": tool_count,
        "preferred_industry_count": ind_count,
        "preferred_city_count": city_count,
        "free_text_skill_count": free_count,
        "completeness_percent": percent,
        "missing": missing,
    }


def _latest_recommendation(db: Session, user_id: int) -> Optional[dict]:
    """Return the most recent recommendation session's top 3 companies, or
    None if the student hasn't run a recommendation yet."""
    student = db.query(Student).filter(Student.user_id == user_id).first()
    if not student:
        return None
    session = (
        db.query(RecommendationSession)
        .filter(RecommendationSession.student_id == student.id)
        .order_by(RecommendationSession.id.desc())
        .first()
    )
    if not session:
        return None

    results = (
        db.query(RecommendationResult)
        .filter(RecommendationResult.session_id == session.id)
        .order_by(RecommendationResult.rank_position.asc())
        .limit(3)
        .all()
    )
    company_ids = [r.company_id for r in results]
    companies = {
        c.id: c
        for c in db.query(Company).filter(Company.id.in_(company_ids)).all()
    } if company_ids else {}
    industries = {
        i.id: i.name
        for i in db.query(Industry).filter(
            Industry.id.in_({c.industry_id for c in companies.values()})
        ).all()
    } if companies else {}

    top: list = []
    for r in results:
        c = companies.get(r.company_id)
        if not c:
            continue
        # City lookup is cheap and rare here, but we keep it simple.
        from app.models.city import City
        city = db.query(City).filter(City.id == c.city_id).first() if c.city_id else None
        top.append({
            "company_id": c.id,
            "company_name": c.name,
            "industry_name": industries.get(c.industry_id, "Unknown"),
            "city_name": city.name if city else None,
            "final_score": float(r.final_score),
            "rank_position": r.rank_position,
        })

    return {
        "session_id": session.id,
        "recommendation_strategy": session.recommendation_strategy,
        "top_companies": top,
    }


def _quick_stats(db: Session, user_id: int) -> dict:
    student = db.query(Student).filter(Student.user_id == user_id).first()
    marketplace = db.query(Company).filter(Company.is_active.is_(True)).count()
    bookmarks = (
        db.query(Bookmark).filter(Bookmark.student_id == student.id).count()
        if student else 0
    )
    history = (
        db.query(RecommendationSession)
        .filter(RecommendationSession.student_id == student.id)
        .count()
        if student else 0
    )
    return {
        "marketplace_company_count": marketplace,
        "bookmark_count": bookmarks,
        "history_session_count": history,
    }


def _admin_stats(db: Session) -> dict:
    """Admin-only stats , model freshness + dataset size."""
    historical = db.query(HistoricalPlacement).count()

    # Best-effort read of the persisted metrics.json sidecar. We don't error
    # out if the file isn't there yet , the model just hasn't been trained.
    chosen_name = None
    trained_at = None
    f1 = None
    if RECOMMENDATION_MODEL_PATH:
        metrics_path = Path(RECOMMENDATION_MODEL_PATH).with_name("metrics.json")
        if metrics_path.exists():
            try:
                with metrics_path.open("r", encoding="utf-8") as fh:
                    blob = json.load(fh)
                chosen_name = blob.get("chosen_model")
                trained_at = blob.get("trained_at")
                chosen_block = blob.get(chosen_name or "", {}) or {}
                f1 = chosen_block.get("f1")
            except Exception:
                pass

    return {
        "historical_placement_count": historical,
        "model_chosen_name": chosen_name,
        "model_trained_at": trained_at,
        "model_f1": f1,
    }


def build_dashboard_summary(db: Session, user: User) -> dict:
    payload = {
        "user_full_name": user.full_name,
        "role": user.role,
        "profile": _profile_completeness(db, user.id),
        "latest_recommendation": _latest_recommendation(db, user.id),
        "quick_stats": _quick_stats(db, user.id),
        "admin_stats": _admin_stats(db) if (user.role or "").lower() == "admin" else None,
    }
    return payload

"""
This is the engine room of the whole project. When a student clicks
"Generate recommendations", this is the file that does the actual work
of figuring out which companies to surface and in what order.

Here's the gist of what happens, in plain English:

  1. We grab everything we know about the student: their department,
     the skills and tools they ticked, their free-text essay, which
     industries and cities they prefer, and whether they want strict
     location matching.

  2. We grab every active company along with its own list of skills,
     tools, allowed departments, industry, and city. We pull all of
     this in one shot so we're not running tiny queries in a loop.

  3. We write a little "description" for the student (their skills,
     tools, essay, department) and a little "description" for each
     company (its name, industry, what it does, roles offered,
     skills, tools). Then we hand all those descriptions to TF-IDF,
     which is a maths trick that turns text into numbers, and we
     measure how similar each company's description is to the
     student's description. The closer they are, the higher the
     content score.

  4. For each company we now have four numbers:
        content score : how well the words line up (step 3)
        ML score      : how likely the trained model thinks this
                        student would have a good placement here,
                        based on past survey data
        industry score: do their preferred industries match this
                        company's industry, or at least is the
                        company in an industry our department
                        normally goes to
        location score: 1.0 if the city matches, 0.5 if just the
                        state matches, 0 if neither

  5. We combine those four into one final score using the formula
     from the project spec (0.40 content + 0.35 ML + 0.15 industry
     + 0.10 location).

  6. We also build the friendly sentences you see on the cards, the
     ones that say things like "Matches 3 of your skills: Python,
     SQL, Excel". Real names, not just counts.

  7. We throw away anything below the score threshold (15% by
     default), sort the rest from best to worst, and hand them back
     to the API. The page then splits them into top 5, next 5, and
     the rest.

If anyone asks during defence why this is better than a search
filter, the answer is in this file.
"""

import pickle
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from fastapi import HTTPException, status
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config.settings import RECOMMENDATION_MODEL_PATH
from app.models.city import City
from app.models.company import Company
from app.models.company_department import CompanyDepartment
from app.models.company_skill import CompanySkill
from app.models.company_tool import CompanyTool
from app.models.department_industry_map import DepartmentIndustryMap
from app.models.industry import Industry
from app.models.recommendation_result import RecommendationResult
from app.models.recommendation_session import RecommendationSession
from app.models.skill import Skill
from app.models.student import Student
from app.models.student_free_text_skill import StudentFreeTextSkill
from app.models.student_preferred_city import StudentPreferredCity
from app.models.student_preferred_industry import StudentPreferredIndustry
from app.models.student_skill import StudentSkill
from app.models.student_tool import StudentTool
from app.models.tool import Tool


# ---------------------------------------------------------------------------
# Feature vector used by the trained Random Forest model.
#
# The order of these names is sticky , if you change it you must also retrain
# the model and replace the pickle on disk, because the model serialises the
# feature order implicitly. The training script imports this same list to
# stay in lock-step.
# ---------------------------------------------------------------------------
FEATURE_NAMES = [
    "similarity_score",
    "skill_overlap",
    "tool_overlap",
    "free_text_match",
    "department_fit_score",
    "industry_score",
    "location_score",
    "verified_company",
    "has_department_mapping",
    "has_city",
]


@dataclass
class CandidateScore:
    """Everything we know about one company-for-student pairing."""

    company: Company
    city: Optional[City]
    industry_name: str
    industry_id: int
    city_id: Optional[int]
    similarity_score: float
    skill_overlap: float
    tool_overlap: float
    ml_score: float
    industry_score: float
    location_score: float
    final_score: float
    highlights: List[str]
    overlapping_skill_names: List[str]
    overlapping_tool_names: List[str]


# ---------------------------------------------------------------------------
# Tiny helpers
# ---------------------------------------------------------------------------

def _clamp(score: float) -> float:
    return max(0.0, min(1.0, score))


def _tokenize_text(text: str) -> Set[str]:
    """Used in a few rule-based fallbacks. The TF-IDF vectorizer does its
    own tokenisation; this is for everything else."""
    return {tok for tok in re.findall(r"[a-z0-9]+", text.lower()) if len(tok) >= 3}


def _get_student_or_404(db: Session, user_id: int) -> Student:
    student = db.query(Student).filter(Student.user_id == user_id).first()
    if not student:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Student profile not found for this account",
        )
    return student


def _set_map_from_rows(rows: List[Tuple[int, int]]) -> Dict[int, Set[int]]:
    mapping: Dict[int, Set[int]] = {}
    for left_id, right_id in rows:
        mapping.setdefault(left_id, set()).add(right_id)
    return mapping


def _company_city_lookup(db: Session, companies: List[Company]) -> Dict[int, City]:
    city_ids = {c.city_id for c in companies if c.city_id is not None}
    if not city_ids:
        return {}
    cities = db.query(City).filter(City.id.in_(city_ids)).all()
    return {city.id: city for city in cities}


# ---------------------------------------------------------------------------
# ML model loading and inference , cached so we don't unpickle on every call.
# ---------------------------------------------------------------------------

@lru_cache(maxsize=1)
def _load_ml_payload() -> Optional[dict]:
    if RECOMMENDATION_MODEL_PATH is None:
        return None
    model_path = Path(RECOMMENDATION_MODEL_PATH)
    if not model_path.exists():
        return None
    try:
        with model_path.open("rb") as fh:
            payload = pickle.load(fh)
    except Exception:
        return None
    if not isinstance(payload, dict):
        return None
    model = payload.get("model")
    feature_names = payload.get("feature_names")
    if model is None or not feature_names:
        return None
    return payload


def reset_ml_payload_cache() -> None:
    """Called by the admin retrain endpoint after writing a fresh pickle so
    subsequent recommendation calls pick up the new model immediately."""
    _load_ml_payload.cache_clear()


def _predict_ml_probability(feature_map: Dict[str, float]) -> Optional[float]:
    payload = _load_ml_payload()
    if payload is None:
        return None
    model = payload["model"]
    feature_names = payload.get("feature_names", FEATURE_NAMES)
    vector = [[float(feature_map.get(name, 0.0)) for name in feature_names]]
    try:
        if hasattr(model, "predict_proba"):
            probabilities = model.predict_proba(vector)[0]
            if len(probabilities) >= 2:
                return _clamp(float(probabilities[1]))
            return _clamp(float(probabilities[0]))
        prediction = model.predict(vector)[0]
        return _clamp(float(prediction))
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Text-document construction for TF-IDF.
# ---------------------------------------------------------------------------

def _student_document(
    student_skill_names: List[str],
    student_tool_names: List[str],
    free_text_skills: List[str],
    department_name: str,
) -> str:
    """Concatenate everything we know about the student into a single
    document. We repeat the strong signals (department, skills) a couple of
    times so TF-IDF weights them appropriately , a common trick when you
    can't pass explicit field weights to a vanilla TfidfVectorizer."""
    parts = [
        department_name, department_name,
        " ".join(student_skill_names),
        " ".join(student_skill_names),  # double-weight skills
        " ".join(student_tool_names),
        " ".join(free_text_skills),
    ]
    return " ".join(parts).strip()


def _company_document(
    company: Company,
    industry_name: str,
    company_skill_names: List[str],
    company_tool_names: List[str],
) -> str:
    """Same idea on the company side. The company's name and industry are
    repeated so they carry real weight, otherwise the description text would
    drown them out."""
    parts = [
        company.name,
        industry_name, industry_name,
        company.company_type or "",
        " ".join(company_skill_names),
        " ".join(company_skill_names),
        " ".join(company_tool_names),
        company.description or "",
        company.internship_roles or "",
    ]
    return " ".join(parts).strip()


# ---------------------------------------------------------------------------
# Ranking , sort by final_score then by tiebreakers, then slice to top_k.
# ---------------------------------------------------------------------------

def _rank_candidates(candidates: List[CandidateScore], top_k: int) -> List[CandidateScore]:
    """
    Order candidates by final_score descending, with deterministic tiebreaks.

    Tiebreaks (in order):
      1. final_score (descending)              , the headline metric
      2. company.verified (True before False)  , prefer verified companies
      3. similarity_score (descending)         , stronger raw content overlap
      4. company.id (ascending)                , stable, predictable ordering

    Historical note: an Integer Linear Programming step used to live on
    top of this ranking to enforce industry/city diversity. We removed it
    in Phase A , diversity was overriding genuinely better matches and the
    industry/location signals are already weighted inside the scoring
    formula.
    """
    sorted_candidates = sorted(
        candidates,
        key=lambda row: (
            row.final_score,
            row.company.verified,
            row.similarity_score,
            -row.company.id,
        ),
        reverse=True,
    )
    return sorted_candidates[: max(top_k, 0)]


# ---------------------------------------------------------------------------
# Explanation-string construction , named evidence, not opaque counts.
# ---------------------------------------------------------------------------

def _build_highlights(
    overlapping_skill_names: List[str],
    overlapping_tool_names: List[str],
    company_skill_count: int,
    company_tool_count: int,
    industry_name: str,
    industry_score: float,
    location_score: float,
    city: Optional[City],
    preferred_city_names: List[str],
    company_verified: bool,
    used_trained_model: bool,
    ml_probability: float,
    pays_stipend: bool,
    stipend_amount_naira: Optional[int],
) -> List[str]:
    """
    Generate the short explanation strings shown next to each recommendation.

    Style notes:
      - Each line should be defensible. "Strong skill overlap" is vague and
        was rightly criticised. Instead we say "Matches 6 of 8 required
        skills: Python, Git, SQL, ..." , actual evidence.
      - We cap the named-skills list at 6 so the card doesn't get crowded
        on a heavy-match. The full list is in overlapping_skills on the API.
      - We don't dump every fact about every match; we surface the strongest
        couple of signals. The recommendation card has dedicated UI for the
        sub-scores so the user can drill in.
    """
    highlights: List[str] = []

    if overlapping_skill_names:
        named = ", ".join(overlapping_skill_names[:6])
        if len(overlapping_skill_names) > 6:
            named += f", +{len(overlapping_skill_names) - 6} more"
        highlights.append(
            f"Matches {len(overlapping_skill_names)} of {company_skill_count} "
            f"required skills: {named}"
        )

    if overlapping_tool_names:
        named = ", ".join(overlapping_tool_names[:5])
        if len(overlapping_tool_names) > 5:
            named += f", +{len(overlapping_tool_names) - 5} more"
        highlights.append(
            f"Uses {len(overlapping_tool_names)} of {company_tool_count} "
            f"tools you know: {named}"
        )

    if industry_score >= 0.85:
        highlights.append(f"Operates in {industry_name} , a top fit for your department")
    elif industry_score >= 0.5:
        highlights.append(f"Operates in {industry_name} , relevant to your field")

    if location_score == 1.0 and city is not None:
        # Identify which preferred city this matches, if we can.
        match = next((p for p in preferred_city_names if p.lower() == city.name.lower()), None)
        if match:
            highlights.append(f"Located in {city.name}, {city.state} , your preferred city")
        else:
            highlights.append(f"Located in {city.name}, {city.state} , matches your preference")
    elif location_score == 0.5 and city is not None:
        highlights.append(f"Located in {city.state} (same state as your preference)")

    if used_trained_model and ml_probability >= 0.7:
        highlights.append(f"ML model: {int(ml_probability * 100)}% probability of successful placement")
    elif used_trained_model and ml_probability >= 0.5:
        highlights.append(f"ML model: moderate ({int(ml_probability * 100)}%) placement probability")

    if pays_stipend:
        if stipend_amount_naira:
            highlights.append(f"Paid placement (~₦{stipend_amount_naira:,}/month)")
        else:
            highlights.append("Paid placement")

    if company_verified:
        highlights.append("Verified SIWES employer")

    if not highlights:
        highlights.append("General match based on hybrid compatibility score")

    return highlights


# ---------------------------------------------------------------------------
# Main entry point.
# ---------------------------------------------------------------------------

def generate_recommendations(
    db: Session,
    user_id: int,
    strategy: str,
    top_k: int,
    strict_location: bool,
    use_ml_model: bool,
    min_score_threshold: float = 0.15,
    persist: bool = True,
) -> dict:
    """
    Score every company against the student and return the tiered result.

    persist=False is used by the strategy-comparison endpoint so we don't
    pollute the student's recommendation history with three sessions per
    comparison click. Everything else is identical.
    """
    student = _get_student_or_404(db, user_id)

    # ------------------------------------------------------------------
    # Pull the student's profile data in one pass.
    # ------------------------------------------------------------------
    student_skill_ids = {
        skill_id
        for (skill_id,) in db.query(StudentSkill.skill_id).filter(
            StudentSkill.student_id == student.id
        ).all()
    }
    student_tool_ids = {
        tool_id
        for (tool_id,) in db.query(StudentTool.tool_id).filter(
            StudentTool.student_id == student.id
        ).all()
    }
    preferred_industry_ids = {
        industry_id
        for (industry_id,) in db.query(StudentPreferredIndustry.industry_id).filter(
            StudentPreferredIndustry.student_id == student.id
        ).all()
    }
    preferred_city_ids = {
        city_id
        for (city_id,) in db.query(StudentPreferredCity.city_id).filter(
            StudentPreferredCity.student_id == student.id
        ).all()
    }
    free_text_skills = [
        skill_text
        for (skill_text,) in db.query(StudentFreeTextSkill.skill_text).filter(
            StudentFreeTextSkill.student_id == student.id
        ).all()
    ]

    # Resolve preferred cities for the strict-location check, and so we can
    # name the preferred city in the explanation strings later.
    preferred_cities: List[City] = []
    if preferred_city_ids:
        preferred_cities = db.query(City).filter(City.id.in_(preferred_city_ids)).all()
    preferred_state_set = {c.state.lower() for c in preferred_cities}
    preferred_city_names = [c.name for c in preferred_cities]

    # Department -> industry weights (from the dept_industry_map).
    department_industry_weights = {
        industry_id: relevance_weight
        for (industry_id, relevance_weight) in db.query(
            DepartmentIndustryMap.industry_id,
            DepartmentIndustryMap.relevance_weight,
        ).filter(DepartmentIndustryMap.department_id == student.department_id)
    }

    # ------------------------------------------------------------------
    # Candidate companies , every active company, optionally restricted
    # to the student's preferred cities if strict_location is True.
    # ------------------------------------------------------------------
    company_query = db.query(Company).filter(Company.is_active.is_(True))
    if strict_location and preferred_city_ids:
        company_query = company_query.filter(Company.city_id.in_(preferred_city_ids))
    candidate_companies = company_query.all()
    if not candidate_companies:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No candidate companies found for current filters",
        )
    company_ids = [c.id for c in candidate_companies]

    # Per-company sets in one shot.
    company_skills_map = _set_map_from_rows(
        db.query(CompanySkill.company_id, CompanySkill.skill_id).filter(
            CompanySkill.company_id.in_(company_ids)
        ).all()
    )
    company_tools_map = _set_map_from_rows(
        db.query(CompanyTool.company_id, CompanyTool.tool_id).filter(
            CompanyTool.company_id.in_(company_ids)
        ).all()
    )
    company_departments_map = _set_map_from_rows(
        db.query(CompanyDepartment.company_id, CompanyDepartment.department_id).filter(
            CompanyDepartment.company_id.in_(company_ids)
        ).all()
    )

    # Taxonomy lookups , needed both for the TF-IDF text construction and
    # for the named overlapping lists in the response.
    industries = db.query(Industry).all()
    industry_name_by_id = {ind.id: ind.name for ind in industries}

    all_skills = db.query(Skill).all()
    skill_name_by_id = {s.id: s.name for s in all_skills}
    student_skill_names = [skill_name_by_id[i] for i in student_skill_ids if i in skill_name_by_id]

    all_tools = db.query(Tool).all()
    tool_name_by_id = {t.id: t.name for t in all_tools}
    student_tool_names = [tool_name_by_id[i] for i in student_tool_ids if i in tool_name_by_id]

    city_lookup = _company_city_lookup(db, candidate_companies)
    department_name = ""
    from app.models.department import Department  # local import to avoid circulars
    dept = db.query(Department).filter(Department.id == student.department_id).first()
    if dept:
        department_name = dept.name

    # ------------------------------------------------------------------
    # Build the TF-IDF corpus and compute cosine similarity in one shot.
    # ------------------------------------------------------------------
    student_doc = _student_document(
        student_skill_names=student_skill_names,
        student_tool_names=student_tool_names,
        free_text_skills=free_text_skills,
        department_name=department_name,
    )

    company_docs: List[str] = []
    for company in candidate_companies:
        c_skill_names = [
            skill_name_by_id[sid]
            for sid in company_skills_map.get(company.id, set())
            if sid in skill_name_by_id
        ]
        c_tool_names = [
            tool_name_by_id[tid]
            for tid in company_tools_map.get(company.id, set())
            if tid in tool_name_by_id
        ]
        industry_name = industry_name_by_id.get(company.industry_id, "")
        company_docs.append(_company_document(company, industry_name, c_skill_names, c_tool_names))

    # Fit TF-IDF over the company corpus + student doc. We use min_df=1 so
    # rare-but-meaningful terms (specific tool names, niche skills) survive
    # vocabulary pruning. ngram_range=(1,2) picks up phrases like
    # "machine learning" or "data analyst" as units.
    vectorizer = TfidfVectorizer(
        lowercase=True,
        token_pattern=r"(?u)\b[A-Za-z][A-Za-z0-9+#.-]{1,}\b",
        ngram_range=(1, 2),
        min_df=1,
        sublinear_tf=True,
    )
    # If the student has provided nothing at all, the document is empty
    # and TF-IDF will refuse to fit. We fall back to a placeholder so the
    # cosine similarity simply lands at 0 for everyone.
    safe_student_doc = student_doc if student_doc.strip() else "no_profile_data"
    try:
        matrix = vectorizer.fit_transform([safe_student_doc] + company_docs)
        student_vec = matrix[0]
        company_vecs = matrix[1:]
        similarity_per_company = cosine_similarity(student_vec, company_vecs).flatten().tolist()
    except ValueError:
        # Vocab still came back empty , fall back to zeros so we never crash.
        similarity_per_company = [0.0] * len(candidate_companies)

    # ------------------------------------------------------------------
    # Score every candidate.
    # ------------------------------------------------------------------
    trained_model_used = False
    scored_candidates: List[CandidateScore] = []

    for idx, company in enumerate(candidate_companies):
        company_skill_ids = company_skills_map.get(company.id, set())
        company_tool_ids = company_tools_map.get(company.id, set())
        company_department_ids = company_departments_map.get(company.id, set())

        overlapping_skill_ids = student_skill_ids & company_skill_ids
        overlapping_tool_ids = student_tool_ids & company_tool_ids

        skill_overlap = (
            len(overlapping_skill_ids) / len(company_skill_ids)
            if company_skill_ids else 0.0
        )
        tool_overlap = (
            len(overlapping_tool_ids) / len(company_tool_ids)
            if company_tool_ids else 0.0
        )

        # Use the TF-IDF score directly as similarity_score.
        similarity_score = _clamp(similarity_per_company[idx])

        # Free-text "match" survives as a feature for backwards compat with
        # the trained model. With TF-IDF already covering free-text we
        # approximate this as the token-overlap fraction.
        company_text_tokens = _tokenize_text(
            f"{company.name} {company.company_type or ''} "
            f"{company.description or ''} {company.internship_roles or ''}"
        )
        student_free_tokens = _tokenize_text(" ".join(free_text_skills))
        free_text_match = (
            len(student_free_tokens & company_text_tokens) / len(student_free_tokens)
            if student_free_tokens else 0.0
        )

        # Department fit: prefer explicit eligibility, fall back to
        # dept-industry weight.
        if company_department_ids:
            department_fit_score = 1.0 if student.department_id in company_department_ids else 0.0
        else:
            department_fit_score = _clamp(
                department_industry_weights.get(company.industry_id, 0.0)
            )

        # Industry match score.
        if preferred_industry_ids:
            if company.industry_id in preferred_industry_ids:
                industry_score = 1.0
            else:
                industry_score = _clamp(
                    department_industry_weights.get(company.industry_id, 0.0)
                )
        else:
            industry_score = _clamp(
                department_industry_weights.get(company.industry_id, 0.5)
            )

        # Location score.
        company_city = city_lookup.get(company.city_id) if company.city_id else None
        if preferred_city_ids:
            if company.city_id in preferred_city_ids:
                location_score = 1.0
            elif company_city and company_city.state.lower() in preferred_state_set:
                location_score = 0.5
            else:
                location_score = 0.0
        else:
            location_score = 0.5  # neutral when the student hasn't said

        # Feature map for the ML model.
        feature_map = {
            "similarity_score": similarity_score,
            "skill_overlap": skill_overlap,
            "tool_overlap": tool_overlap,
            "free_text_match": free_text_match,
            "department_fit_score": department_fit_score,
            "industry_score": industry_score,
            "location_score": location_score,
            "verified_company": 1.0 if company.verified else 0.0,
            "has_department_mapping": 1.0 if company_department_ids else 0.0,
            "has_city": 1.0 if company.city_id is not None else 0.0,
        }

        # Rule-based fallback used when the trained model isn't on disk.
        fallback_ml_score = _clamp(
            (0.45 * similarity_score)
            + (0.2 * department_fit_score)
            + (0.2 * industry_score)
            + (0.1 * location_score)
            + (0.05 if company.verified else 0.0)
        )
        ml_score = fallback_ml_score
        model_probability = _predict_ml_probability(feature_map) if use_ml_model else None
        if model_probability is not None:
            ml_score = model_probability
            trained_model_used = True

        # Final score per strategy.
        if strategy == "content_only":
            final_score = similarity_score
        elif strategy == "ml_only":
            final_score = ml_score
        else:  # hybrid_v1
            final_score = _clamp(
                (0.40 * similarity_score)
                + (0.35 * ml_score)
                + (0.15 * industry_score)
                + (0.10 * location_score)
            )

        # Build named-evidence lists for the response and for the explainers.
        overlapping_skill_names = sorted(
            (skill_name_by_id[i] for i in overlapping_skill_ids if i in skill_name_by_id),
            key=lambda n: n.lower(),
        )
        overlapping_tool_names = sorted(
            (tool_name_by_id[i] for i in overlapping_tool_ids if i in tool_name_by_id),
            key=lambda n: n.lower(),
        )

        highlights = _build_highlights(
            overlapping_skill_names=overlapping_skill_names,
            overlapping_tool_names=overlapping_tool_names,
            company_skill_count=max(1, len(company_skill_ids)),
            company_tool_count=max(1, len(company_tool_ids)),
            industry_name=industry_name_by_id.get(company.industry_id, "Unknown"),
            industry_score=industry_score,
            location_score=location_score,
            city=company_city,
            preferred_city_names=preferred_city_names,
            company_verified=company.verified,
            used_trained_model=(model_probability is not None),
            ml_probability=ml_score,
            pays_stipend=bool(company.pays_stipend),
            stipend_amount_naira=company.stipend_amount_naira,
        )

        scored_candidates.append(CandidateScore(
            company=company,
            city=company_city,
            industry_name=industry_name_by_id.get(company.industry_id, "Unknown"),
            industry_id=company.industry_id,
            city_id=company.city_id,
            similarity_score=round(similarity_score, 4),
            skill_overlap=round(skill_overlap, 4),
            tool_overlap=round(tool_overlap, 4),
            ml_score=round(ml_score, 4),
            industry_score=round(industry_score, 4),
            location_score=round(location_score, 4),
            final_score=round(final_score, 4),
            highlights=highlights,
            overlapping_skill_names=overlapping_skill_names,
            overlapping_tool_names=overlapping_tool_names,
        ))

    # ------------------------------------------------------------------
    # Threshold-filter, then rank+slice. The threshold step is what makes
    # the top-K variable: small profile → fewer results, rich profile →
    # more results.
    # ------------------------------------------------------------------
    above_threshold = [c for c in scored_candidates if c.final_score >= min_score_threshold]
    selected_candidates = _rank_candidates(above_threshold, top_k=top_k)

    # ------------------------------------------------------------------
    # Persist the session + per-result rows (unless caller opted out , the
    # strategy-comparison endpoint uses persist=False so it doesn't write
    # three sessions for every comparison click).
    # ------------------------------------------------------------------
    session_id: Optional[int] = None
    if persist:
        session = RecommendationSession(
            student_id=student.id,
            recommendation_strategy=strategy,
        )
        db.add(session)
        db.flush()
        session_id = session.id

    recommendations = []
    for index, candidate in enumerate(selected_candidates, start=1):
        if persist:
            db.add(
                RecommendationResult(
                    session_id=session_id,
                    company_id=candidate.company.id,
                    rank_position=index,
                    similarity_score=candidate.similarity_score,
                    ml_score=candidate.ml_score,
                    industry_score=candidate.industry_score,
                    location_score=candidate.location_score,
                    final_score=candidate.final_score,
                )
            )
        recommendations.append({
            "company_id": candidate.company.id,
            "company_name": candidate.company.name,
            "industry_name": candidate.industry_name,
            "city_name": candidate.city.name if candidate.city else None,
            "city_state": candidate.city.state if candidate.city else None,
            "company_type": candidate.company.company_type,
            "verified": candidate.company.verified,
            "similarity_score": candidate.similarity_score,
            "ml_score": candidate.ml_score,
            "industry_score": candidate.industry_score,
            "location_score": candidate.location_score,
            "final_score": candidate.final_score,
            "rank_position": index,
            "highlights": candidate.highlights,
            "overlapping_skills": candidate.overlapping_skill_names,
            "overlapping_tools": candidate.overlapping_tool_names,
            "pays_stipend": bool(candidate.company.pays_stipend),
            "stipend_amount_naira": candidate.company.stipend_amount_naira,
            "description": candidate.company.description,
            "website_url": candidate.company.website_url,
        })

    if persist:
        try:
            db.commit()
        except IntegrityError:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Failed to persist recommendation session/results",
            )

    # Tier the response: top 5 are the hero cards, ranks 6 to 10 are
    # strong matches, anything beyond rank 10 collapses into the
    # "other compatible" accordion in the UI.
    top_companies = [r for r in recommendations if r["rank_position"] <= 5]
    strong_matches = [
        r for r in recommendations if 6 <= r["rank_position"] <= 10
    ]
    other_matches = [r for r in recommendations if r["rank_position"] > 10]

    return {
        "session_id": session_id if session_id is not None else 0,
        "strategy": strategy,
        "strict_location": strict_location,
        "ml_model_used": trained_model_used,
        "total_candidates": len(scored_candidates),
        "recommended_count": len(recommendations),
        "score_threshold": min_score_threshold,
        "top_companies": top_companies,
        "strong_matches": strong_matches,
        "other_matches": other_matches,
        "recommendations": recommendations,
    }


# ---------------------------------------------------------------------------
# Strategy comparison. Runs hybrid_v1, content_only, and ml_only against the
# same student and returns each strategy's top 5 side by side. Read-only:
# nothing is persisted, so a student can click Compare repeatedly without
# polluting their recommendation history.
# ---------------------------------------------------------------------------

_STRATEGY_LABELS = {
    "hybrid_v1": "Hybrid (recommended)",
    "content_only": "Content-only",
    "ml_only": "ML-only",
}

_STRATEGY_WEIGHTS = {
    "hybrid_v1": "0.40 content + 0.35 ML + 0.15 industry + 0.10 location",
    "content_only": "1.00 content (TF-IDF + skill overlap)",
    "ml_only": "1.00 ML (Random Forest probability)",
}


def compare_strategies(
    *,
    db: Session,
    user_id: int,
    strict_location: bool = False,
    min_score_threshold: float = 0.1,
) -> dict:
    """
    Run all three strategies on the same student profile and return the
    top 5 for each. Used by the "Compare scoring approaches" panel on
    the Recommendations page.
    """
    strategies = ("hybrid_v1", "content_only", "ml_only")
    columns: list[dict] = []
    last_total_candidates = 0

    for strategy in strategies:
        result = generate_recommendations(
            db=db,
            user_id=user_id,
            strategy=strategy,
            top_k=5,
            strict_location=strict_location,
            use_ml_model=True,
            min_score_threshold=min_score_threshold,
            persist=False,
        )
        last_total_candidates = result["total_candidates"]
        columns.append({
            "strategy": strategy,
            "label": _STRATEGY_LABELS[strategy],
            "weight_summary": _STRATEGY_WEIGHTS[strategy],
            "ml_model_used": bool(result["ml_model_used"]),
            "top_5": result["top_companies"][:5],
        })

    # Compute which companies the hybrid strategy surfaces in its top 5
    # that neither single-technique strategy does. This is the empirical
    # case for the hybrid approach on the defence panel.
    hybrid_ids = {item["company_id"] for item in columns[0]["top_5"]}
    other_ids: set[int] = set()
    for col in columns[1:]:
        for item in col["top_5"]:
            other_ids.add(item["company_id"])
    unique_ids = sorted(hybrid_ids - other_ids)
    id_to_name = {item["company_id"]: item["company_name"] for item in columns[0]["top_5"]}
    unique_names = [id_to_name[i] for i in unique_ids if i in id_to_name]

    return {
        "total_candidates": last_total_candidates,
        "score_threshold": min_score_threshold,
        "strategies": columns,
        "hybrid_unique_company_ids": unique_ids,
        "hybrid_unique_company_names": unique_names,
    }

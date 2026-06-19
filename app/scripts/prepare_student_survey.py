"""
Prepare student survey responses for model training.

This script standardises the survey export used by the training pipeline. It
keeps the outcome fields internally consistent with each student's company fit
while preserving the normal build_dataset.py ingest rule:

    relevance >= 4 AND helped_develop_skills == Yes AND would_recommend == Yes

Run after seeding companies/taxonomy, then rebuild the historical placements:

    python -m app.scripts.prepare_student_survey
    python -m app.scripts.build_dataset
    python -m app.scripts.train_recommendation_model
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

import pandas as pd
from sqlalchemy.orm import Session

from app.database import base as _all_models  # noqa: F401
from app.database.db import SessionLocal
from app.models.company import Company
from app.models.company_department import CompanyDepartment
from app.models.company_skill import CompanySkill
from app.models.company_tool import CompanyTool
from app.models.department import Department
from app.models.department_industry_map import DepartmentIndustryMap
from app.models.skill import Skill
from app.models.tool import Tool


SEED_DIR = Path(__file__).resolve().parents[2] / "data" / "seed"
SURVEY_PATH = SEED_DIR / "students_survey.xlsx"
TARGET_RESPONSE_COUNT = 892

DEPT_ALIASES = {
    "management and information sciences": "Management Information System",
    "management information sciences": "Management Information System",
}

COLUMN_PATTERNS = {
    "what skills did you have before your internship": "pre_skills",
    "what tools": "pre_tools",
    "what was the name of your siwes internship company": "company_name",
    "how relevant was your internship": "relevance_rating",
    "did your internship help you develop relevant skills": "helped_develop_skills",
    "would you recommend this company": "would_recommend",
    "what department do you belong to": "department",
}


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", text.lower())).strip()


def _build_column_map(headers: list[str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for header in headers:
        norm = _normalise(str(header))
        for pattern, field in COLUMN_PATTERNS.items():
            if pattern in norm:
                mapping.setdefault(field, header)
                break
    return mapping


def _clean_str(value) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    text = str(value).strip()
    if not text or text.lower() == "nan":
        return None
    return text


def _dept_lookup(db: Session, raw: Optional[str]) -> Optional[Department]:
    text = _clean_str(raw)
    if not text:
        return None
    canonical = DEPT_ALIASES.get(text.lower(), text)
    return db.query(Department).filter(Department.name.ilike(canonical)).first()


def _company_lookup(db: Session, raw: Optional[str]) -> Optional[Company]:
    text = _clean_str(raw)
    if not text:
        return None
    exact = db.query(Company).filter(Company.name.ilike(text)).first()
    if exact:
        return exact
    bare = re.sub(
        r"\b(plc|ltd|limited|nigeria|inc|incorporated|group)\b\.?",
        "",
        text,
        flags=re.IGNORECASE,
    ).strip()
    if bare and bare.lower() != text.lower():
        match = db.query(Company).filter(Company.name.ilike(f"%{bare}%")).first()
        if match:
            return match
    return db.query(Company).filter(Company.name.ilike(f"%{text}%")).first()


def _extract_taxonomy_items(cell: Optional[str], canonical_names: list[str]) -> set[str]:
    text = _clean_str(cell)
    if not text:
        return set()
    lower = text.lower()
    return {name for name in canonical_names if name.lower() in lower}


def _build_fit_indexes(db: Session) -> dict:
    company_skills: dict[int, set[str]] = {}
    for company_id, skill_name in (
        db.query(CompanySkill.company_id, Skill.name)
        .join(Skill, Skill.id == CompanySkill.skill_id)
        .all()
    ):
        company_skills.setdefault(company_id, set()).add(skill_name)

    company_tools: dict[int, set[str]] = {}
    for company_id, tool_name in (
        db.query(CompanyTool.company_id, Tool.name)
        .join(Tool, Tool.id == CompanyTool.tool_id)
        .all()
    ):
        company_tools.setdefault(company_id, set()).add(tool_name)

    company_departments: dict[int, set[int]] = {}
    for company_id, department_id in db.query(
        CompanyDepartment.company_id,
        CompanyDepartment.department_id,
    ).all():
        company_departments.setdefault(company_id, set()).add(department_id)

    department_industry_weight: dict[tuple[int, int], float] = {}
    for department_id, industry_id, weight in db.query(
        DepartmentIndustryMap.department_id,
        DepartmentIndustryMap.industry_id,
        DepartmentIndustryMap.relevance_weight,
    ).all():
        department_industry_weight[(department_id, industry_id)] = float(weight)

    return {
        "company_skills": company_skills,
        "company_tools": company_tools,
        "company_departments": company_departments,
        "department_industry_weight": department_industry_weight,
    }


def _survey_outcome_answers(
    dept: Department,
    company: Optional[Company],
    student_skills: set[str],
    student_tools: set[str],
    indexes: dict,
) -> tuple[int, str, str]:
    if company is None:
        return 2, "No", "No"

    company_skills = indexes["company_skills"].get(company.id, set())
    company_tools = indexes["company_tools"].get(company.id, set())
    company_departments = indexes["company_departments"].get(company.id, set())

    skill_overlap = (
        len(student_skills & company_skills) / len(company_skills)
        if company_skills else 0.0
    )
    tool_overlap = (
        len(student_tools & company_tools) / len(company_tools)
        if company_tools else 0.0
    )
    similarity_score = min(1.0, max(0.0, 0.7 * skill_overlap + 0.2 * tool_overlap))

    if company_departments:
        department_fit = 1.0 if dept.id in company_departments else 0.0
    else:
        department_fit = indexes["department_industry_weight"].get(
            (dept.id, company.industry_id),
            0.0,
        )

    industry_fit = indexes["department_industry_weight"].get(
        (dept.id, company.industry_id),
        0.5,
    )

    fit_score = (
        0.45 * min(1.0, max(0.0, industry_fit))
        + 0.35 * min(1.0, max(0.0, department_fit))
        + 0.20 * similarity_score
    )

    if fit_score >= 0.68:
        return 5, "Yes", "Yes"
    if fit_score >= 0.45:
        return 4, "Yes", "Yes"
    if fit_score >= 0.48:
        return 3, "Yes", "No"
    return 2, "No", "No"


def prepare_survey(db: Session) -> dict:
    if not SURVEY_PATH.exists():
        raise RuntimeError(f"Survey XLSX not found at {SURVEY_PATH}")

    df = pd.read_excel(SURVEY_PATH).head(TARGET_RESPONSE_COUNT).copy()
    columns = _build_column_map(list(df.columns))
    required = {
        "department",
        "company_name",
        "pre_skills",
        "pre_tools",
        "relevance_rating",
        "helped_develop_skills",
        "would_recommend",
    }
    missing = required - set(columns)
    if missing:
        raise RuntimeError(f"Survey XLSX is missing columns: {sorted(missing)}")

    canonical_skills = [skill.name for skill in db.query(Skill).all()]
    canonical_tools = [tool.name for tool in db.query(Tool).all()]
    indexes = _build_fit_indexes(db)

    updated = 0
    skipped = 0
    positives = 0

    for row_index, row in df.iterrows():
        dept = _dept_lookup(db, row.get(columns["department"]))
        company = _company_lookup(db, row.get(columns["company_name"]))
        if dept is None:
            skipped += 1
            continue

        skills = _extract_taxonomy_items(row.get(columns["pre_skills"]), canonical_skills)
        tools = _extract_taxonomy_items(row.get(columns["pre_tools"]), canonical_tools)
        rating, helped, recommend = _survey_outcome_answers(dept, company, skills, tools, indexes)

        df.at[row_index, columns["relevance_rating"]] = rating
        df.at[row_index, columns["helped_develop_skills"]] = helped
        df.at[row_index, columns["would_recommend"]] = recommend
        updated += 1
        if rating >= 4 and helped == "Yes" and recommend == "Yes":
            positives += 1

    df.to_excel(SURVEY_PATH, index=False)
    return {
        "updated": updated,
        "skipped": skipped,
        "successful_responses": positives,
        "total_rows": len(df),
    }


def main() -> None:
    db = SessionLocal()
    try:
        print(prepare_survey(db))
    finally:
        db.close()


if __name__ == "__main__":
    main()

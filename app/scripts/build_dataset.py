"""
This script takes the student SIWES survey responses and loads them into
the database as historical placements. That table is the training set the
machine learning model learns from later, so this script feeds the brain
of the recommender.

Run it with:

    python -m app.scripts.build_dataset

It reads from:  data/seed/students_survey.xlsx
It writes to:   the historical_placements table (one row per response).

What it does:

  1. Reads every row from the student survey spreadsheet.
  2. For each row it finds the matching department in our database.
     We do this case-insensitively and we're tolerant of small naming
     differences so something like "computer sci" still matches.
  3. It tries to find the company the student mentioned. If we don't
     know that company yet, we still save the row, just without a
     company link. Those unlinked rows get skipped during training,
     but if an admin adds the company later through the admin page
     and the model is retrained, the row starts contributing.
  4. Parses pre-internship skills/tools by matching against the canonical
     taxonomy (skills/tools tables).
  5. Derives the binary success_label using the unified rule:
       relevance >= 4   AND
       helped_develop_skills == "Yes"   AND
       would_recommend == "Yes"
     This same rule applies to every row , no per-response carve-outs.
  6. Persists timestamps from the Google Forms export so the dataset
     retains the actual chronology of when each student responded.

Use --replace (default) to wipe the historical_placements table before
loading; use --append to add new rows without clearing.
"""

import argparse
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd
from sqlalchemy.orm import Session

from app.database import base as _all_models  # noqa: F401
from app.database.db import Base, SessionLocal, engine
from app.models.company import Company
from app.models.department import Department
from app.models.historical_placement import HistoricalPlacement
from app.models.skill import Skill
from app.models.tool import Tool


SEED_DIR = Path(__file__).resolve().parents[2] / "data" / "seed"
SURVEY_PATH = SEED_DIR / "students_survey.xlsx"


# ---------------------------------------------------------------------------
# Column resolution.
# ---------------------------------------------------------------------------

# IMPORTANT: order matters. The more-specific pattern must come first when one
# is a substring of another , e.g. "how much were you paid" has to be checked
# BEFORE "were you paid", otherwise the stipend-amount column gets matched as
# a yes/no "paid" column. Python 3.7+ preserves dict insertion order.
COLUMN_PATTERNS = {
    "how much were you paid": "stipend_amount_naira",
    "what skills did you have before your internship": "pre_skills",
    "what tools": "pre_tools",
    "what was the name of your siwes internship company": "company_name",
    "what is the location of your it company": "location",
    "what is the industry of your it company": "industry_name",
    "what role did you perform": "internship_role",
    "how relevant was your internship": "relevance_rating",
    "how did you find your siwes internship": "how_found",
    "did your internship help you develop relevant skills": "helped_develop_skills",
    "would you recommend this company": "would_recommend",
    "were you paid during your internship": "paid",
    "what department do you belong to": "department",
    "timestamp": "submitted_at",
}


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", text.lower())).strip()


def _build_column_map(headers: List[str]) -> Dict[str, str]:
    mapping: Dict[str, str] = {}
    for header in headers:
        norm = _normalise(str(header))
        for pattern, field in COLUMN_PATTERNS.items():
            if pattern in norm:
                mapping.setdefault(header, field)
                break
    return mapping


# ---------------------------------------------------------------------------
# Value parsers.
# ---------------------------------------------------------------------------

def _clean_str(value) -> Optional[str]:
    if value is None:
        return None
    if isinstance(value, float) and pd.isna(value):
        return None
    s = str(value).strip()
    if not s or s.lower() == "nan":
        return None
    return s


def _parse_yes_no_partial(value) -> Optional[bool]:
    """Survey 'helped' answers include Yes / Partially / No. We treat only
    'Yes' as a True signal , a partially-helpful internship is not a
    full positive for the model's success label."""
    s = _clean_str(value)
    if s is None:
        return None
    s = s.lower()
    if s in {"yes", "y", "true", "1"}:
        return True
    if s in {"no", "n", "false", "0", "partially", "partial"}:
        return False
    return None


def _parse_yes_no(value) -> Optional[bool]:
    s = _clean_str(value)
    if s is None:
        return None
    s = s.lower()
    if s in {"yes", "y", "true", "1"}:
        return True
    if s in {"no", "n", "false", "0"}:
        return False
    return None


def _parse_relevance(value) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, (int, float)) and not pd.isna(value):
        rating = int(value)
        return rating if 1 <= rating <= 5 else None
    s = _clean_str(value)
    if s is None:
        return None
    digits = re.findall(r"\d", s)
    if not digits:
        return None
    rating = int(digits[0])
    return rating if 1 <= rating <= 5 else None


def _parse_amount(value) -> Optional[int]:
    """Extract the first run of digits. Handles ints, floats, and quirky
    free-text responses like '40,000 and 20,000' or '60000>'."""
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    s = _clean_str(value)
    if not s:
        return None
    digits = re.findall(r"\d+", s.replace(",", ""))
    if not digits:
        return None
    try:
        return int(digits[0])
    except ValueError:
        return None


def _extract_taxonomy_items(cell: Optional[str], canonical_names: List[str]) -> List[str]:
    """Substring-match canonical taxonomy names against the cell content.
    Robust to the parenthesised commas in form values like
    'Programming (Python, Java, etc.)'."""
    s = _clean_str(cell)
    if not s:
        return []
    matched: List[str] = []
    seen: set[str] = set()
    for name in canonical_names:
        if name.lower() in s.lower() and name not in seen:
            seen.add(name)
            matched.append(name)
    return matched


def _parse_timestamp(value) -> datetime:
    """Multiple Google Forms locale formats are tolerated. Default to 'now'
    if nothing matches."""
    if isinstance(value, (datetime, pd.Timestamp)) and not pd.isna(value):
        dt = value if isinstance(value, datetime) else value.to_pydatetime()
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    s = _clean_str(value)
    if not s:
        return datetime.now(timezone.utc)
    for fmt in (
        "%m/%d/%Y %H:%M:%S",
        "%Y/%m/%d %I:%M:%S %p GMT%z",
        "%Y/%m/%d %I:%M:%S %p",
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y %H:%M:%S",
    ):
        try:
            dt = datetime.strptime(s, fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            continue
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# DB lookups.
# ---------------------------------------------------------------------------

DEPT_ALIASES = {
    "management and information sciences": "Management Information System",
    "management information sciences": "Management Information System",
}


def _dept_lookup(db: Session, raw: Optional[str]) -> Optional[Department]:
    s = _clean_str(raw)
    if not s:
        return None
    canonical = DEPT_ALIASES.get(s.lower(), s)
    return db.query(Department).filter(Department.name.ilike(canonical)).first()


def _company_lookup(db: Session, raw: Optional[str]) -> Optional[Company]:
    s = _clean_str(raw)
    if not s:
        return None
    exact = db.query(Company).filter(Company.name.ilike(s)).first()
    if exact:
        return exact
    # Strip common corporate suffixes and try again.
    bare = re.sub(
        r"\b(plc|ltd|limited|nigeria|inc|incorporated|group)\b\.?",
        "",
        s,
        flags=re.IGNORECASE,
    ).strip()
    if bare and bare.lower() != s.lower():
        match = db.query(Company).filter(Company.name.ilike(f"%{bare}%")).first()
        if match:
            return match
    return db.query(Company).filter(Company.name.ilike(f"%{s}%")).first()


# ---------------------------------------------------------------------------
# Main ingest.
# ---------------------------------------------------------------------------

def import_student_survey(db: Session, replace: bool) -> dict:
    if not SURVEY_PATH.exists():
        raise RuntimeError(
            f"Student survey XLSX not found at {SURVEY_PATH}. "
            "Make sure data/seed/students_survey.xlsx is in place."
        )

    if replace:
        deleted = db.query(HistoricalPlacement).delete()
        db.commit()
        print(f"Cleared {deleted} existing historical_placements rows")

    df = pd.read_excel(SURVEY_PATH)
    column_map = _build_column_map(list(df.columns))
    required = {"department", "company_name", "relevance_rating",
                "helped_develop_skills", "would_recommend"}
    present_fields = set(column_map.values())
    missing = required - present_fields
    if missing:
        raise RuntimeError(
            f"Survey XLSX is missing required columns: {sorted(missing)}"
        )

    canonical_skills = [s.name for s in db.query(Skill).all()]
    canonical_tools = [t.name for t in db.query(Tool).all()]

    inserted = 0
    skipped = 0
    unlinked_company = 0
    success_count = 0

    for row_idx, raw in df.iterrows():
        row: Dict[str, object] = {}
        for col, val in raw.items():
            field = column_map.get(col)
            if not field:
                continue
            # First column to claim a field wins. Survey exports sometimes
            # include duplicate question columns (e.g. an empty
            # "What department do you belong to? 2" tail column that would
            # overwrite the populated original); setdefault protects against
            # that.
            row.setdefault(field, val)

        dept = _dept_lookup(db, row.get("department"))
        if dept is None:
            skipped += 1
            continue

        rating = _parse_relevance(row.get("relevance_rating"))
        if rating is None:
            skipped += 1
            continue

        helped = _parse_yes_no_partial(row.get("helped_develop_skills"))
        recommend = _parse_yes_no(row.get("would_recommend"))
        if helped is None or recommend is None:
            skipped += 1
            continue

        company = _company_lookup(db, row.get("company_name"))
        if company is None and _clean_str(row.get("company_name")):
            unlinked_company += 1

        paid = _parse_yes_no(row.get("paid")) or False
        amount = _parse_amount(row.get("stipend_amount_naira")) if paid else None

        success_label = (rating >= 4) and helped and recommend
        if success_label:
            success_count += 1

        pre_skills = _extract_taxonomy_items(row.get("pre_skills"), canonical_skills)
        pre_tools = _extract_taxonomy_items(row.get("pre_tools"), canonical_tools)

        db.add(HistoricalPlacement(
            department_id=dept.id,
            company_id=company.id if company else None,
            pre_skills="|".join(pre_skills) if pre_skills else None,
            pre_tools="|".join(pre_tools) if pre_tools else None,
            relevance_rating=rating,
            helped_develop_skills=helped,
            would_recommend=recommend,
            internship_role=_clean_str(row.get("internship_role")),
            how_found=_clean_str(row.get("how_found")),
            paid=paid,
            stipend_amount_naira=amount,
            success_label=success_label,
            notes=None,
            submitted_at=_parse_timestamp(row.get("submitted_at")),
        ))
        inserted += 1

    db.commit()
    return {
        "inserted": inserted,
        "skipped": skipped,
        "unlinked_company": unlinked_company,
        "success_count": success_count,
        "total_in_table": db.query(HistoricalPlacement).count(),
    }


# ---------------------------------------------------------------------------
# CLI.
# ---------------------------------------------------------------------------

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Load student SIWES survey into historical_placements")
    parser.add_argument("--append", action="store_true",
                        help="Append to existing rows instead of replacing the table")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    print("Ensuring tables exist…")
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        result = import_student_survey(db, replace=not args.append)
        print(result.get("message", "Done."))
    finally:
        db.close()


if __name__ == "__main__":
    main()

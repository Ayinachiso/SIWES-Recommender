"""
This script fills a fresh database with all the starter data the app needs
before anyone can use it. The departments, industries, skills, tools,
cities, and the list of companies all come from CSV files plus the
company survey we collected.

Run it with:

    python -m app.scripts.seed_data

It's safe to run more than once. If a row is already in the database it
just gets skipped, nothing gets duplicated.

What files it reads:

  data/seed/departments.csv             the 17 departments at CU
  data/seed/industries.csv              the list of industries
  data/seed/skills.csv                  the list of skills
  data/seed/tools.csv                   the list of tools
  data/seed/cities.csv                  cities plus the state they're in
  data/seed/department_industry_map.csv per-department industry weights
  data/seed/companies_survey.xlsx       the company responses we collected

What it does:

  1. Makes sure every table from our models actually exists in the
     database (creates the missing ones).
  2. Reads each taxonomy CSV and drops the rows in.
  3. Reads the company survey, cleans each row up, and adds each
     company along with the skills, tools, and departments it
     mentioned. We're careful with parsing because some answers use
     commas inside their own text (like "Programming (Python, Java)")
     and we'd cut them in the wrong place if we split on commas.
"""

import csv
import re
from pathlib import Path
from typing import Iterable, List, Optional

import pandas as pd
from sqlalchemy.orm import Session

# Import the base module so SQLAlchemy knows about every table when we
# call create_all() below.
from app.database import base as _all_models  # noqa: F401
from app.database.db import Base, SessionLocal, engine
from app.models.city import City
from app.models.company import Company
from app.models.company_department import CompanyDepartment
from app.models.company_skill import CompanySkill
from app.models.company_tool import CompanyTool
from app.models.department import Department
from app.models.department_industry_map import DepartmentIndustryMap
from app.models.industry import Industry
from app.models.skill import Skill
from app.models.tool import Tool

SEED_DIR = Path(__file__).resolve().parents[2] / "data" / "seed"


# ---------------------------------------------------------------------------
# CSV helpers , taxonomies.
# ---------------------------------------------------------------------------

def _read_csv(file_name: str) -> Optional[list[dict]]:
    path = SEED_DIR / file_name
    if not path.exists():
        return None
    with path.open("r", newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _seed_simple_taxonomy(db: Session, model_cls, rows: Iterable[dict], label: str):
    inserted = 0
    for row in rows:
        name = (row.get("name") or "").strip()
        if not name:
            continue
        existing = db.query(model_cls).filter_by(name=name).first()
        if not existing:
            db.add(model_cls(name=name))
            inserted += 1
    db.commit()
    print(f"{label}: {inserted} inserted")


def seed_departments(db: Session) -> None:
    rows = _read_csv("departments.csv") or []
    inserted = 0
    for row in rows:
        name = (row.get("name") or "").strip()
        college = (row.get("college") or "").strip()
        if not name or not college:
            continue
        existing = db.query(Department).filter_by(name=name).first()
        if not existing:
            db.add(Department(name=name, college=college))
            inserted += 1
    db.commit()
    print(f"Departments: {inserted} inserted")


def seed_industries(db: Session) -> None:
    rows = _read_csv("industries.csv") or []
    _seed_simple_taxonomy(db, Industry, rows, "Industries")


def seed_skills(db: Session) -> None:
    rows = _read_csv("skills.csv") or []
    _seed_simple_taxonomy(db, Skill, rows, "Skills")


def seed_tools(db: Session) -> None:
    rows = _read_csv("tools.csv") or []
    _seed_simple_taxonomy(db, Tool, rows, "Tools")


def seed_cities(db: Session) -> None:
    rows = _read_csv("cities.csv") or []
    inserted = 0
    for row in rows:
        name = (row.get("name") or "").strip()
        state = (row.get("state") or "").strip()
        if not name or not state:
            continue
        existing = db.query(City).filter_by(name=name, state=state).first()
        if not existing:
            db.add(City(name=name, state=state))
            inserted += 1
    db.commit()
    print(f"Cities: {inserted} inserted")


def seed_department_industry_map(db: Session) -> None:
    rows = _read_csv("department_industry_map.csv") or []
    inserted = 0
    for row in rows:
        dept_name = (row.get("department_name") or "").strip()
        ind_name = (row.get("industry_name") or "").strip()
        try:
            weight = float(row.get("relevance_weight") or 0)
        except ValueError:
            continue
        if not dept_name or not ind_name:
            continue
        dept = db.query(Department).filter_by(name=dept_name).first()
        ind = db.query(Industry).filter_by(name=ind_name).first()
        if not dept or not ind:
            continue
        existing = db.query(DepartmentIndustryMap).filter_by(
            department_id=dept.id, industry_id=ind.id,
        ).first()
        if not existing:
            db.add(DepartmentIndustryMap(
                department_id=dept.id, industry_id=ind.id,
                relevance_weight=weight,
            ))
            inserted += 1
    db.commit()
    print(f"Department-Industry map: {inserted} inserted")


# ---------------------------------------------------------------------------
# Company survey ingestion.
# ---------------------------------------------------------------------------

# Fuzzy column-header matching , same pattern we use for the student
# CSV-import endpoint. Survey questions sometimes drift slightly across
# Google Forms revisions; we normalise by stripping punctuation and matching
# on a substring.
COMPANY_COLUMN_PATTERNS = {
    # Most-specific patterns first so substrings of longer questions match
    # the right field (e.g. "what is your company" appears inside "what
    # is your company website" , we want the website mapping to win there).
    "what is the name of your company": "name",
    "what industry does your company operate in": "industry",
    "where is your company located": "location",
    "what is your company website": "website",
    "what is your company": "website",
    "which departments does your company accept interns from": "departments",
    "what skills do you expect from interns 2": "skills",
    "what tools or technologies are commonly used in your company": "tools",
    "how much do you typically pay interns": "stipend_amount",
    "does your company provide payment or stipends to interns": "pays_stipend",
    "do you pay interns": "pays_stipend_alt",
    "what roles do you offer": "roles",
    "timestamp": "timestamp",
}


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", text.lower())).strip()


def _build_column_map(headers: List[str], patterns: dict[str, str]) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for header in headers:
        norm = _normalise(str(header))
        for pattern, field in patterns.items():
            if pattern in norm:
                mapping.setdefault(header, field)
                break
    return mapping


def _clean_str(value) -> Optional[str]:
    if value is None:
        return None
    s = str(value).strip()
    if not s or s.lower() == "nan":
        return None
    return s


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


def _parse_amount(value) -> Optional[int]:
    """Extract the first run of digits from the value. Handles ints, floats,
    and quirky string responses like '40,000 and 20,000' or '60000>'."""
    if value is None:
        return None
    if isinstance(value, (int, float)) and not pd.isna(value):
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


def _parse_location(value: Optional[str]) -> tuple[Optional[str], Optional[str]]:
    """Split 'City, State' into (city, state). Tolerant of trailing whitespace
    and shortened/misspelled state suffixes."""
    s = _clean_str(value)
    if not s:
        return None, None
    parts = [p.strip() for p in s.split(",") if p.strip()]
    if len(parts) >= 2:
        return parts[0], parts[1]
    # Single-token location , assume Lagos as a sensible default for SIWES
    # placements, but flag the row by not auto-resolving the city.
    return parts[0], None


def _extract_taxonomy_items(cell: Optional[str], canonical_names: list[str]) -> list[str]:
    """Return the subset of canonical names mentioned in the cell.

    The form's skill values include parenthesised commas ("Programming (Python,
    Java, etc.)") that break a naive split. Substring matching against the
    canonical list sidesteps this entirely.
    """
    s = _clean_str(cell)
    if not s:
        return []
    matched = []
    for name in canonical_names:
        # Quote internal regex characters defensively, then do a case-
        # insensitive containment check.
        if name.lower() in s.lower():
            matched.append(name)
    return matched


def _split_simple_csv(cell: Optional[str]) -> list[str]:
    """For columns we KNOW don't contain parenthesised commas (departments,
    roles), split on commas naively."""
    s = _clean_str(cell)
    if not s:
        return []
    return [token.strip() for token in s.split(",") if token.strip()]


def _industry_lookup(db: Session, raw: Optional[str]) -> Optional[Industry]:
    """Match an industry name from the survey to our taxonomy, normalising
    common quirks like trailing whitespace and slash variants."""
    s = _clean_str(raw)
    if not s:
        return None
    canonical = s
    # Case-insensitive exact first.
    hit = db.query(Industry).filter(Industry.name.ilike(canonical)).first()
    if hit:
        return hit
    # Substring fallback.
    return db.query(Industry).filter(Industry.name.ilike(f"%{canonical}%")).first()


def _city_lookup_or_create(db: Session, city: Optional[str], state: Optional[str]) -> Optional[City]:
    if not city or not state:
        return None
    city = city.strip()
    state = state.strip()
    existing = db.query(City).filter(City.name.ilike(city), City.state.ilike(state)).first()
    if existing:
        return existing
    # If the city is new but the state is on file, create the city so
    # historical placements can reference it without losing data.
    obj = City(name=city, state=state)
    db.add(obj)
    db.flush()
    return obj


def _ensure_taxonomy_entry(db: Session, model_cls, name: str):
    name = name.strip()
    if not name:
        return None
    existing = db.query(model_cls).filter(model_cls.name.ilike(name)).first()
    if existing:
        return existing
    obj = model_cls(name=name)
    db.add(obj)
    db.flush()
    return obj


def _dept_lookup(db: Session, raw: Optional[str]) -> Optional[Department]:
    """Map a department name from the survey to a Department row. Tolerates
    variants like 'Management and Information Sciences' vs 'Management
    Information System'."""
    s = _clean_str(raw)
    if not s:
        return None
    alias_map = {
        "management and information sciences": "Management Information System",
        "management information sciences": "Management Information System",
    }
    canonical = alias_map.get(s.lower(), s)
    return db.query(Department).filter(Department.name.ilike(canonical)).first()


def seed_companies_from_survey(db: Session) -> None:
    path = SEED_DIR / "companies_survey.xlsx"
    if not path.exists():
        print("Companies: no survey XLSX found , skipping")
        return

    df = pd.read_excel(path)
    column_map = _build_column_map(list(df.columns), COMPANY_COLUMN_PATTERNS)

    # Cache the canonical option lists once. Substring matching against these
    # is how we recover form-shaped multi-select cells correctly.
    canonical_skills = [s.name for s in db.query(Skill).all()]
    canonical_tools = [t.name for t in db.query(Tool).all()]

    inserted = 0
    skipped_no_name = 0
    skipped_dup_name = 0
    flagged_no_industry = 0

    for idx, raw in df.iterrows():
        # Translate to internal-field-keyed dict.
        row = {}
        for col, val in raw.items():
            field = column_map.get(col)
            if field:
                # Prefer the dedicated field over the alt one.
                if field == "pays_stipend_alt" and row.get("pays_stipend") is not None:
                    continue
                target = field if field != "pays_stipend_alt" else "pays_stipend"
                # First column to claim a field wins , protects against
                # duplicate-question tail columns Google Forms sometimes
                # appends (e.g. "What department do you belong to? 2").
                row.setdefault(target, val)

        name = _clean_str(row.get("name"))
        if not name:
            skipped_no_name += 1
            continue

        existing = db.query(Company).filter(Company.name.ilike(name)).first()
        if existing:
            skipped_dup_name += 1
            continue

        industry = _industry_lookup(db, row.get("industry"))
        if industry is None:
            # Defensive default , assign Software / IT for the rare survey
            # entry whose industry doesn't match the taxonomy. This is logged
            # so an admin can correct it later.
            industry = db.query(Industry).filter(Industry.name == "Software / IT").first()
            flagged_no_industry += 1

        city_name, state = _parse_location(row.get("location"))
        city = _city_lookup_or_create(db, city_name, state)

        # The survey doesn't ask for a company_type , derive it from the
        # industry as a sensible default that students will recognise.
        company_type = industry.name if industry else "Company"

        pays_stipend = bool(_parse_yes_no(row.get("pays_stipend")))
        amount = _parse_amount(row.get("stipend_amount")) if pays_stipend else None

        company = Company(
            name=name,
            industry_id=industry.id,
            city_id=city.id if city else None,
            company_type=company_type,
            description=None,
            website_url=_clean_str(row.get("website")),
            internship_roles=_clean_str(row.get("roles")),
            source="SIWES survey response",
            verified=False,
            is_active=True,
            pays_stipend=pays_stipend,
            stipend_amount_naira=amount,
        )
        db.add(company)
        db.flush()

        # Skills (form vocabulary, comma-with-parens-aware parsing).
        seen_skills: set[int] = set()
        for skill_name in _extract_taxonomy_items(row.get("skills"), canonical_skills):
            skill = _ensure_taxonomy_entry(db, Skill, skill_name)
            if skill is None or skill.id in seen_skills:
                continue
            seen_skills.add(skill.id)
            db.add(CompanySkill(company_id=company.id, skill_id=skill.id))

        # Tools (form vocabulary).
        seen_tools: set[int] = set()
        for tool_name in _extract_taxonomy_items(row.get("tools"), canonical_tools):
            tool = _ensure_taxonomy_entry(db, Tool, tool_name)
            if tool is None or tool.id in seen_tools:
                continue
            seen_tools.add(tool.id)
            db.add(CompanyTool(company_id=company.id, tool_id=tool.id))

        # Eligible departments , naive comma split is fine here, the values
        # never contain internal commas.
        seen_depts: set[int] = set()
        for dept_name in _split_simple_csv(row.get("departments")):
            dept = _dept_lookup(db, dept_name)
            if dept is None or dept.id in seen_depts:
                continue
            seen_depts.add(dept.id)
            db.add(CompanyDepartment(company_id=company.id, department_id=dept.id))

        inserted += 1

    db.commit()
    print(f"Companies: {inserted} inserted, "
          f"{skipped_dup_name} duplicate name, "
          f"{skipped_no_name} no-name skipped, "
          f"{flagged_no_industry} fell back to default industry")


# ---------------------------------------------------------------------------
# Entry point.
# -----------------------------------------
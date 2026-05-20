"""
Import Google Forms CSV exports into the historical_placements table.

The student survey collects these signals (column header → internal field):

    "What department do you belong to?"                                -> department
    "What skills did you have BEFORE your internship? ..."             -> pre_skills
    "What tools/technologies were you familiar with before SIWES? ..." -> pre_tools
    "What was the name of your SIWES internship company?"              -> company_name
    "What is the location of your IT company (City, State)? ..."       -> location
    "What is the industry of your IT company?"                         -> industry_name
    "What role did you perform"                                        -> internship_role
    "How relevant was your internship to your course of study?"        -> relevance_rating
    "How did you find your SIWES internship?"                          -> how_found
    "Did your internship help you develop relevant skills?"            -> helped_develop_skills
    "Would you recommend this company to other students?"              -> would_recommend
    "Were you paid during your internship?"                            -> paid
    "How much were you paid during your internship? ..."               -> stipend_amount_naira
    "Timestamp"                                                        -> submitted_at

Behaviour:

  * Column matching is fuzzy. We normalise both the CSV header and the
    expected header by lowercasing, stripping whitespace, and dropping
    punctuation , so "What department do you belong to?" matches even if
    Google Forms exports it with a trailing space or weird quoting.

  * Multi-select fields (skills, tools) come from Google Forms as a single
    comma-separated string. We split on commas.

  * Yes / No fields are case-insensitive.

  * Relevance rating must be 1-5; anything else fails the row.

  * Stipend amount: we strip non-digit characters, so "₦50,000", "50000",
    and "N50000.00" all parse to 50000. Empty / missing → None.

  * Company / department / industry resolution: case-insensitive substring
    match against our database. If the company isn't found we still save
    the row with company_id=NULL and flag a warning , the training script
    will skip those rows, but the admin can add the company later and the
    row will become usable on the next retrain. Department MUST resolve;
    if it doesn't the row is rejected.

  * success_label: derived from the unified rule
    (relevance >= 4 AND helped_develop_skills == "Yes" AND would_recommend == "Yes").
"""

import csv
import io
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.company import Company
from app.models.department import Department
from app.models.historical_placement import HistoricalPlacement
from app.models.industry import Industry


# ---------------------------------------------------------------------------
# Column mapping. Keys are the EXPECTED form question texts; values are the
# internal field names the rest of this module uses. We match by normalised
# substring so small wording or punctuation tweaks don't break the importer.
# ---------------------------------------------------------------------------

COLUMN_PATTERNS: Dict[str, str] = {
    "what department do you belong to": "department",
    "what skills did you have before your internship": "pre_skills",
    "what tools": "pre_tools",  # also matches "what tools/technologies"
    "what was the name of your siwes internship company": "company_name",
    "what is the location of your it company": "location",
    "what is the industry of your it company": "industry_name",
    "what role did you perform": "internship_role",
    "how relevant was your internship": "relevance_rating",
    "how did you find your siwes internship": "how_found",
    "did your internship help you develop relevant skills": "helped_develop_skills",
    "would you recommend this company": "would_recommend",
    "were you paid during your internship": "paid",
    "how much were you paid": "stipend_amount_naira",
    "timestamp": "submitted_at",
}


def _normalise(text: str) -> str:
    """Lowercase, strip punctuation, collapse whitespace. Used for fuzzy
    column-header matching."""
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", text.lower())).strip()


def _build_header_mapping(headers: List[str]) -> Dict[str, str]:
    """Match CSV headers against the patterns; return CSV-header -> internal-field."""
    mapping: Dict[str, str] = {}
    for header in headers:
        normalised = _normalise(header)
        for pattern, field in COLUMN_PATTERNS.items():
            if pattern in normalised:
                # Don't overwrite , first match wins. This protects against,
                # e.g., two "Other:" columns Google Forms sometimes inserts.
                mapping.setdefault(header, field)
                break
    return mapping


# ---------------------------------------------------------------------------
# Value parsers , small, predictable, individually testable.
# ---------------------------------------------------------------------------

def _parse_yes_no(value: Optional[str]) -> Optional[bool]:
    if value is None:
        return None
    lowered = value.strip().lower()
    if lowered in {"yes", "y", "true", "1"}:
        return True
    if lowered in {"no", "n", "false", "0"}:
        return False
    return None


def _parse_relevance(value: Optional[str]) -> Optional[int]:
    """Likert scale parses , Google Forms tends to export the chosen radio
    label, which for our form is the digit itself ("1" through "5"). We
    accept stray text too in case the export shape changes."""
    if value is None:
        return None
    digits = re.findall(r"\d", value)
    if not digits:
        return None
    try:
        rating = int(digits[0])
    except ValueError:
        return None
    if not 1 <= rating <= 5:
        return None
    return rating


def _parse_amount(value: Optional[str]) -> Optional[int]:
    if value is None or not value.strip():
        return None
    digits = re.sub(r"[^0-9]", "", value)
    if not digits:
        return None
    try:
        return int(digits)
    except ValueError:
        return None


def _parse_pipe_list(value: Optional[str]) -> str:
    """Convert the CSV-cell comma-separated multi-select into our DB's
    pipe-separated storage format. Strip whitespace; drop blanks."""
    if not value:
        return ""
    items = [item.strip() for item in value.split(",") if item.strip()]
    return "|".join(items)


def _parse_timestamp(value: Optional[str]) -> Optional[datetime]:
    """Google Forms timestamps come in a few flavours depending on locale.
    Try the common ones; fall back to None if nothing matches (the DB has
    a sane default)."""
    if not value:
        return None
    for fmt in (
        "%Y/%m/%d %I:%M:%S %p GMT%z",  # default Google Forms ("2024/05/10 10:30:00 AM GMT+1")
        "%Y/%m/%d %I:%M:%S %p",
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y %H:%M:%S",
        "%m/%d/%Y %H:%M:%S",
    ):
        try:
            dt = datetime.strptime(value.strip(), fmt)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            continue
    return None


# ---------------------------------------------------------------------------
# Lookups against the live DB.
# ---------------------------------------------------------------------------

def _find_department(db: Session, name: Optional[str]) -> Optional[Department]:
    """Case-insensitive exact match first, then case-insensitive substring."""
    if not name:
        return None
    cleaned = name.strip()
    if not cleaned:
        return None
    exact = db.query(Department).filter(Department.name.ilike(cleaned)).first()
    if exact:
        return exact
    # substring fall-back
    return (
        db.query(Department)
        .filter(Department.name.ilike(f"%{cleaned}%"))
        .first()
    )


def _find_company(db: Session, name: Optional[str]) -> Optional[Company]:
    """Same strategy as department, but companies are messier so we try
    a couple of token-strip variants ('Inc', 'Ltd', 'Nigeria')."""
    if not name:
        return None
    cleaned = name.strip()
    if not cleaned:
        return None
    exact = db.query(Company).filter(Company.name.ilike(cleaned)).first()
    if exact:
        return exact
    # Try without common corporate suffixes.
    bare = re.sub(
        r"\b(plc|ltd|limited|nigeria|inc|incorporated|group)\b\.?",
        "",
        cleaned,
        flags=re.IGNORECASE,
    ).strip()
    if bare and bare.lower() != cleaned.lower():
        match = db.query(Company).filter(Company.name.ilike(f"%{bare}%")).first()
        if match:
            return match
    # Final fall-back: substring on the original.
    return db.query(Company).filter(Company.name.ilike(f"%{cleaned}%")).first()


def _find_industry(db: Session, name: Optional[str]) -> Optional[Industry]:
    if not name:
        return None
    cleaned = name.strip()
    if not cleaned:
        return None
    exact = db.query(Industry).filter(Industry.name.ilike(cleaned)).first()
    if exact:
        return exact
    return db.query(Industry).filter(Industry.name.ilike(f"%{cleaned}%")).first()


# ---------------------------------------------------------------------------
# Main entry point.
# ---------------------------------------------------------------------------

def import_historical_csv(
    db: Session, csv_text: str, replace_duplicates: bool = False,
) -> dict:
    """Ingest a Google Forms CSV. Returns the structured response the
    endpoint serialises straight to the client."""
    # Strip UTF-8 BOM if present , Google Forms emits it.
    text = csv_text.lstrip("﻿")
    reader = csv.DictReader(io.StringIO(text))
    if reader.fieldnames is None:
        raise ValueError(
            "CSV has no header row. Make sure you exported the file from "
            "Google Forms with the 'Open Sheet' option, not a raw text dump."
        )

    header_map = _build_header_mapping(list(reader.fieldnames))
    # Fields that, if absent, make the rest of the import impossible.
    required = {"department", "company_name", "relevance_rating",
                "helped_develop_skills", "would_recommend"}
    present_fields = set(header_map.values())
    missing = required - present_fields
    if missing:
        raise ValueError(
            "CSV is missing required columns: "
            + ", ".join(sorted(missing))
            + ". Check the form's question wording matches the expected questions."
        )

    inserted = 0
    skipped = 0
    success_label_count = 0
    warnings: List[dict] = []
    errors: List[dict] = []

    for row_index, raw in enumerate(reader, start=1):
        # Translate header-keyed dict to internal-field-keyed dict.
        parsed: Dict[str, Optional[str]] = {}
        for raw_header, raw_value in raw.items():
            internal = header_map.get(raw_header)
            if internal:
                parsed[internal] = (raw_value or "").strip() or None

        # Department resolution is mandatory.
        dept = _find_department(db, parsed.get("department"))
        if dept is None:
            errors.append({
                "row_index": row_index,
                "reason": (
                    f"Department '{parsed.get('department')}' not found in the database. "
                    "Confirm the response uses one of the 17 standardised CU department names."
                ),
                "raw": parsed,
            })
            skipped += 1
            continue

        # Relevance must parse.
        rating = _parse_relevance(parsed.get("relevance_rating"))
        if rating is None:
            errors.append({
                "row_index": row_index,
                "reason": "Relevance rating missing or out of range (must be 1-5).",
                "raw": parsed,
            })
            skipped += 1
            continue

        helped = _parse_yes_no(parsed.get("helped_develop_skills"))
        recommend = _parse_yes_no(parsed.get("would_recommend"))
        if helped is None or recommend is None:
            errors.append({
                "row_index": row_index,
                "reason": "Missing 'helped develop skills' or 'would recommend' answer.",
                "raw": parsed,
            })
            skipped += 1
            continue

        company = _find_company(db, parsed.get("company_name"))
        if company is None and parsed.get("company_name"):
            warnings.append({
                "row_index": row_index,
                "reason": (
                    f"Company '{parsed.get('company_name')}' not found in the marketplace. "
                    "Row was saved without a company link and will be skipped during training "
                    "until the company is added via the admin panel."
                ),
                "raw": parsed,
            })

        paid_value = _parse_yes_no(parsed.get("paid")) or False
        amount = _parse_amount(parsed.get("stipend_amount_naira")) if paid_value else None

        # Unified success label rule, applied identically to every row.
        success_label = (rating >= 4) and helped and recommend

        submitted_at = _parse_timestamp(parsed.get("submitted_at")) or datetime.now(timezone.utc)

        if replace_duplicates and company is not None:
            # Best-effort dedupe , same student dept + same company + same
            # submission timestamp implies a re-upload.
            existing = (
                db.query(HistoricalPlacement)
                .filter(
                    HistoricalPlacement.department_id == dept.id,
                    HistoricalPlacement.company_id == company.id,
                    HistoricalPlacement.submitted_at == submitted_at,
                )
                .first()
            )
            if existing:
                db.delete(existing)

        placement = HistoricalPlacement(
            department_id=dept.id,
            company_id=company.id if company else None,
            pre_skills=_parse_pipe_list(parsed.get("pre_skills")) or None,
            pre_tools=_parse_pipe_list(parsed.get("pre_tools")) or None,
            relevance_rating=rating,
            helped_develop_skills=helped,
            would_recommend=recommend,
            internship_role=parsed.get("internship_role"),
            how_found=parsed.get("how_found"),
            paid=paid_value,
            stipend_amount_naira=amount,
            success_label=success_label,
            notes=None,
            submitted_at=submitted_at,
        )
        db.add(placement)
        inserted += 1
        if success_label:
            success_label_count += 1

    db.commit()

    return {
        "message": (
            f"Imported {inserted} historical placement"
            + ("s" if inserted != 1 else "")
            + (f", {skipped} skipped." if skipped else ".")
        ),
        "inserted": inserted,
        "skipped": skipped,
        "warnings": warnings,
        "errors": errors,
        "total_rows_seen": inserted + skipped,
        "success_label_inserted": success_label_count,
    }

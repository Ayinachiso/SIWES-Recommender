"""
HistoricalPlacement , one row per past SIWES survey response.

This table is the training set for the recommendation model. Each row
represents a student who completed SIWES at a company, captured along
with the signals we use to derive the success label. Rows come from the
canonical student survey XLSX in data/seed/, plus any additional CSV
exports an admin uploads through /admin/historical-placements/import-csv.

Schema notes:

  - pre_skills / pre_tools are stored as pipe-separated strings
    ("Python|Git|SQL") rather than a join table on purpose: training
    reads this table in bulk and splits on the pipe; we never query it
    relationally. Keeping it denormalised keeps the training script
    simple and the table easy to import from a single CSV / XLSX row.

  - relevance_rating is the 1-5 Likert from the student survey.

  - success_label is *derived* at ingest time from three signals:
        relevance_rating >= 4 AND helped_develop_skills AND would_recommend
    so the training script doesn't have to re-derive it on every run, and
    an admin browsing the table can see exactly what label any row
    contributed.

  - submitted_at is the timestamp of the Google Forms submission, preserved
    so the dataset retains chronological order across the project's
    collection period.
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    ForeignKey,
    Integer,
    SmallInteger,
    String,
    Text,
)

from app.database.db import Base


class HistoricalPlacement(Base):
    __tablename__ = "historical_placements"

    id = Column(Integer, primary_key=True, index=True)

    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=True, index=True)

    pre_skills = Column(Text, nullable=True)
    pre_tools = Column(Text, nullable=True)

    relevance_rating = Column(SmallInteger, nullable=False)
    helped_develop_skills = Column(Boolean, nullable=False, default=False)
    would_recommend = Column(Boolean, nullable=False, default=False)
    internship_role = Column(String(200), nullable=True)
    how_found = Column(String(200), nullable=True)

    paid = Column(Boolean, nullable=False, default=False)
    stipend_amount_naira = Column(Integer, nullable=True)

    success_label = Column(Boolean, nullable=False, default=False, index=True)

    notes = Column(Text, nullable=True)

    submitted_at = Column(
        DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

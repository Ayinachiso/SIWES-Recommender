from sqlalchemy import Column, Integer, String, Text, Boolean, ForeignKey
from app.database.db import Base


class Company(Base):
    """
    A SIWES-capable company.

    `verified` is admin-managed (a coordinator flips it true once the company
    is confirmed as a legitimate SIWES placement option). `is_active` lets us
    soft-delete companies without losing the historical placement rows that
    reference them.

    Stipend fields were added in Phase B because (a) students absolutely care
    about paid vs unpaid before applying, and (b) it gives the recommendation
    cards a useful extra signal to display next to the score. `pays_stipend`
    is the headline boolean; `stipend_amount_naira` is best-effort , many
    companies are vague about exact figures or pay in non-cash benefits like
    transport, so this column is nullable.
    """

    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), unique=True, nullable=False)
    industry_id = Column(Integer, ForeignKey("industries.id"), nullable=False)
    city_id = Column(Integer, ForeignKey("cities.id"), nullable=True)
    company_type = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    website_url = Column(Text, nullable=True)
    internship_roles = Column(Text, nullable=True)
    source = Column(Text, nullable=True)
    verified = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)

    # Stipend info , see class docstring for context.
    pays_stipend = Column(Boolean, default=False, nullable=False)
    stipend_amount_naira = Column(Integer, nullable=True)

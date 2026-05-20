"""
Pydantic schemas for the recommendation endpoint.

The recommender exposes a single POST endpoint that scores every active
company against the student's profile and returns a tiered ranked list,
each entry annotated with sub-scores, the actual overlapping skills and
tools (named, not just counted), and a few human-readable highlights
explaining why the company was picked.

The compatibility score is the weighted linear combination defined in the
project specification:

        Score(s, c) = 0.40 * CS(s, c)      # content similarity (TF-IDF)
                    + 0.35 * ML(s, c)      # Random Forest placement probability
                    + 0.15 * IM(s, c)      # industry match
                    + 0.10 * LM(s, c)      # location match

Response shape:
  * Three tiers (top_companies / strong_matches / other_matches) on top
    of the flat `recommendations` list, so the UI can render the
    prominent top 5 differently from ranks 6-10 and the long tail.
  * Each RecommendationItem carries the actual named overlapping skills
    and tools plus the company's stipend information, so the cards can
    show genuine evidence rather than vague counts.
  * The request takes a `min_score_threshold` plus an optional hard
    `top_k` cap (default 50). Companies below the threshold are dropped
    entirely.
"""

from typing import List, Literal, Optional

from pydantic import BaseModel, Field


# We expose three strategies so the thesis can compare them side-by-side:
#   - hybrid_v1   : the full weighted formula (recommended for production)
#   - content_only: only TF-IDF / skill overlap, no ML, no industry, no city
#   - ml_only     : only the Random Forest probability
RecommendationStrategy = Literal["hybrid_v1", "content_only", "ml_only"]


class GenerateRecommendationRequest(BaseModel):
    """Inputs for POST /students/recommendations/generate."""

    strategy: RecommendationStrategy = "hybrid_v1"
    top_k: int = Field(default=50, ge=1, le=100)
    min_score_threshold: float = Field(default=0.15, ge=0.0, le=1.0)
    strict_location: bool = False
    use_ml_model: bool = True


class RecommendationItem(BaseModel):
    """One company in the ranked recommendation list."""

    company_id: int
    company_name: str
    industry_name: str
    city_name: Optional[str]
    city_state: Optional[str]
    company_type: str
    verified: bool
    similarity_score: float
    ml_score: float
    industry_score: float
    location_score: float
    final_score: float
    rank_position: int
    highlights: List[str]
    overlapping_skills: List[str] = Field(default_factory=list)
    overlapping_tools: List[str] = Field(default_factory=list)
    pays_stipend: bool = False
    stipend_amount_naira: Optional[int] = None
    description: Optional[str] = None
    website_url: Optional[str] = None


class GenerateRecommendationResponse(BaseModel):
    """Response payload , tiered ranked list plus metadata for the UI."""

    session_id: int
    strategy: RecommendationStrategy
    strict_location: bool
    ml_model_used: bool
    total_candidates: int
    recommended_count: int
    score_threshold: float
    top_companies: List[RecommendationItem]
    strong_matches: List[RecommendationItem]
    other_matches: List[RecommendationItem]
    recommendations: List[RecommendationItem]


# ---------------------------------------------------------------------------
# Strategy comparison , runs all three strategies side-by-side on the same
# student. Read-only; does not persist a recommendation session.
# ---------------------------------------------------------------------------


class StrategyComparisonItem(BaseModel):
    """One strategy column in the comparison panel."""

    strategy: RecommendationStrategy
    label: str
    weight_summary: str
    ml_model_used: bool
    top_5: List[RecommendationItem]


class StrategyComparisonResponse(BaseModel):
    """Side-by-side view of all three strategies for the same student."""

    total_candidates: int
    score_threshold: float
    strategies: List[StrategyComparisonItem]
    hybrid_unique_company_ids: List[int]
    hybrid_unique_company_names: List[str]

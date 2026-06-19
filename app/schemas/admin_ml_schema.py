"""
Pydantic schemas for the admin ML endpoints.

These shapes mirror what train_recommendation_model.py writes into
metrics.json, so the admin UI can render the comparison panel directly.
"""

from typing import Dict, Literal, Optional

from pydantic import BaseModel


class ModelMetrics(BaseModel):
    """The per-model block of metrics , one for LR, one for RF."""

    accuracy: float
    precision: float
    recall: float
    f1: float
    roc_auc: Optional[float] = None
    cv_f1_mean: Optional[float] = None
    cv_f1_std: Optional[float] = None
    decision_threshold: Optional[float] = None
    target_met: Optional[bool] = None
    confusion_matrix: Dict[str, int] = {}
    feature_importance: Dict[str, float] = {}


class MLMetricsResponse(BaseModel):
    """GET /admin/ml/metrics."""

    chosen_model: Literal["random_forest", "logistic_regression"]
    trained_at: str
    samples_total: int
    samples_dropped_unresolved_company: int
    target_accuracy: Optional[float] = None
    target_recall: Optional[float] = None
    class_distribution: Dict[str, int] = {}
    random_forest: ModelMetrics
    logistic_regression: ModelMetrics


class MLRetrainResponse(BaseModel):
    """POST /admin/ml/retrain , same payload, plus a friendly message."""

    message: str
    metrics: MLMetricsResponse

"""
Admin ML endpoints.

  GET  /admin/ml/metrics  - inspect the current persisted metrics blob.
  POST /admin/ml/retrain  - retrain the model right now and return the
                            new metrics. Synchronous (fast on thesis-scale
                            data).
"""

from fastapi import APIRouter, Depends

from app.models.user import User
from app.schemas.admin_ml_schema import MLMetricsResponse, MLRetrainResponse
from app.services.admin_ml_service import get_metrics, trigger_retrain
from app.services.auth_guard import get_current_admin


router = APIRouter(prefix="/admin/ml", tags=["Admin / ML"])


@router.get("/metrics", response_model=MLMetricsResponse)
def read_metrics(_admin: User = Depends(get_current_admin)):
    """Return the metrics blob written by the most recent training run."""
    return get_metrics()


@router.post("/retrain", response_model=MLRetrainResponse)
def retrain(_admin: User = Depends(get_current_admin)):
    """Retrain the recommendation model from the historical_placements
    table. Returns the new metrics on success."""
    metrics = trigger_retrain()
    return {"message": "Model retrained successfully", "metrics": metrics}

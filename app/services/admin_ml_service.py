"""
Admin ML service , read metrics, trigger retrains.

The retrain function runs the actual training script in-process. It also:
  - guards against concurrent retrains via a lockfile on disk;
  - clears the recommendation service's model cache after a fresh pickle
    is written so the next API request picks up the new model immediately;
  - shapes errors as HTTPExceptions so the router stays thin.
"""

import json
from pathlib import Path
from typing import Dict, Optional

from fastapi import HTTPException, status

from app.config.settings import RECOMMENDATION_MODEL_PATH


def _metrics_path() -> Path:
    """Companion file to the model pickle, named "metrics.json"."""
    if RECOMMENDATION_MODEL_PATH is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="RECOMMENDATION_MODEL_PATH is not configured",
        )
    return Path(RECOMMENDATION_MODEL_PATH).with_name("metrics.json")


def _lock_path() -> Path:
    """Marker file we touch while a retrain is in flight."""
    return Path(RECOMMENDATION_MODEL_PATH).with_name(".retrain_lock")


def get_metrics() -> Dict:
    """Return the persisted metrics blob, or 404 if the model has never
    been trained."""
    path = _metrics_path()
    if not path.exists():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=(
                "No model metrics on disk yet. Run "
                "`python -m app.scripts.train_recommendation_model` "
                "or hit POST /admin/ml/retrain to train one."
            ),
        )
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def trigger_retrain() -> Dict:
    """Run the trainer in-process. Guards against concurrent retrains.

    NB: training on 1k rows is fast (a few seconds with sklearn on a laptop)
    so we run it synchronously and just return the new metrics. If the
    dataset grows to the point where retraining takes minutes we can hand
    this off to a background task , but for the thesis-scale data it would
    be overengineering.
    """
    lock = _lock_path()
    if lock.exists():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A retrain is already in progress. Try again in a moment.",
        )

    lock.parent.mkdir(parents=True, exist_ok=True)
    lock.touch()
    try:
        # Lazy import so the router module doesn't pull sklearn at import time.
        from app.scripts.train_recommendation_model import train_model
        # Invalidate the recommender's cached model so the new pickle is
        # picked up on the next call to generate_recommendations().
        from app.services.recommendation_service import reset_ml_payload_cache

        metrics = train_model()
        reset_ml_payload_cache()
        return metrics
    except RuntimeError as exc:
        # train_model() raises RuntimeError for friendly errors like
        # "historical_placements is empty". Surface those to the admin.
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        )
    finally:
        try:
            lock.unlink(missing_ok=True)
        except Exception:
            # Lock file removal is best-effort , if it fails the worst
            # outcome is the next retrain will 409 until someone cleans it up.
            pass

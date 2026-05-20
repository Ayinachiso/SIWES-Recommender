"""
This script teaches the machine learning model. It looks at every past
placement we have on record and figures out which factors tend to predict
a successful internship. The model it produces is what the recommender
uses to score new students against companies.

Run it with:

    python -m app.scripts.train_recommendation_model

Here's what happens step by step:

  1. We read every row from the historical_placements table. These
     are the survey responses past students gave us, loaded earlier
     by the build_dataset script or uploaded by an admin as a CSV.

  2. For each row we look at the company in question and pull its
     industry, city, allowed departments, skills, and tools.

  3. We turn each row into a row of numbers (the "feature vector").
     The list of numbers is exactly the same list the live system
     builds when a real student asks for recommendations. Keeping
     these two lists matched is the single most important rule: if
     they drift apart the model gets confused.

  4. The thing we're trying to predict is whether the placement was
     a success or not. We already decided that when we loaded the
     survey, using a simple rule: it counts as a success if the
     student rated the relevance 4 or 5 out of 5, said it helped
     them develop skills, and said they'd recommend the company.

  5. We split the data 80% for training and 20% for testing. Then
     we train two different models: a simple Logistic Regression as
     a baseline, and a stronger Random Forest. We score both with
     accuracy, precision, recall, F1, and ROC-AUC. We also run
     5-fold cross-validation so we have an honest sense of how well
     each one generalises. The better-scoring model becomes the
     production model. Both sets of numbers (and the feature
     importance bars) get saved to a JSON file so the admin page
     can show them.

For defence day this gives you four useful things to point at: a
direct LR-vs-RF comparison, cross-validation numbers that show the
model isn't just memorising, feature importance bars that tell you
which signals are doing the work, and the actual model file the
running system loads.
"""

import json
import pickle
import random
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Tuple

from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    accuracy_score, f1_score, precision_score, recall_score, roc_auc_score,
)
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline

from app.config.settings import RECOMMENDATION_MODEL_PATH
from app.database.db import SessionLocal
from app.models.city import City
from app.models.company import Company
from app.models.company_department import CompanyDepartment
from app.models.company_skill import CompanySkill
from app.models.company_tool import CompanyTool
from app.models.department_industry_map import DepartmentIndustryMap
from app.models.historical_placement import HistoricalPlacement


# Must match the order used at inference time. Don't reorder without
# retraining and replacing the pickle. The recommender will refuse to use
# a model whose feature_names disagree with its own.
FEATURE_NAMES = [
    "similarity_score",
    "skill_overlap",
    "tool_overlap",
    "free_text_match",
    "department_fit_score",
    "industry_score",
    "location_score",
    "verified_company",
    "has_department_mapping",
    "has_city",
]


def _clamp(value: float) -> float:
    return max(0.0, min(1.0, value))


# -----------------------------------------------------------------------------
# Feature engineering , mirrors the live recommender's logic line-for-line
# so training and inference stay in lock-step.
# -----------------------------------------------------------------------------

def _build_company_indexes(db) -> dict:
    """One-shot indexes so we don't hit the DB once per row."""
    company_skills: dict[int, set[int]] = {}
    for cid, sid in db.query(CompanySkill.company_id, CompanySkill.skill_id).all():
        company_skills.setdefault(cid, set()).add(sid)

    company_tools: dict[int, set[int]] = {}
    for cid, tid in db.query(CompanyTool.company_id, CompanyTool.tool_id).all():
        company_tools.setdefault(cid, set()).add(tid)

    company_depts: dict[int, set[int]] = {}
    for cid, did in db.query(CompanyDepartment.company_id, CompanyDepartment.department_id).all():
        company_depts.setdefault(cid, set()).add(did)

    dept_industry_weight: dict[Tuple[int, int], float] = {}
    rows = db.query(
        DepartmentIndustryMap.department_id,
        DepartmentIndustryMap.industry_id,
        DepartmentIndustryMap.relevance_weight,
    ).all()
    for did, iid, w in rows:
        dept_industry_weight[(did, iid)] = float(w)

    city_state: dict[int, str] = {
        c.id: (c.state or "").lower() for c in db.query(City).all()
    }

    companies_by_id: dict[int, Company] = {
        c.id: c for c in db.query(Company).all()
    }

    from app.models.skill import Skill
    from app.models.tool import Tool
    skill_id_by_name: dict[str, int] = {s.name: s.id for s in db.query(Skill).all()}
    tool_id_by_name: dict[str, int] = {t.name: t.id for t in db.query(Tool).all()}

    return {
        "company_skills": company_skills,
        "company_tools": company_tools,
        "company_depts": company_depts,
        "dept_industry_weight": dept_industry_weight,
        "city_state": city_state,
        "companies_by_id": companies_by_id,
        "skill_id_by_name": skill_id_by_name,
        "tool_id_by_name": tool_id_by_name,
    }


def _names_to_ids(names_pipe: str | None, id_by_name: dict) -> set[int]:
    if not names_pipe:
        return set()
    return {
        id_by_name[n.strip()]
        for n in names_pipe.split("|")
        if n.strip() and n.strip() in id_by_name
    }


def _engineer_features(row: HistoricalPlacement, idx: dict) -> List[float] | None:
    """Build the 10-feature vector for one historical placement.
    Returns None when the row references a company we cannot resolve ,
    those rows get dropped from training rather than corrupting the model."""
    company = idx["companies_by_id"].get(row.company_id) if row.company_id else None
    if company is None:
        return None

    company_skill_ids = idx["company_skills"].get(company.id, set())
    company_tool_ids = idx["company_tools"].get(company.id, set())
    company_dept_ids = idx["company_depts"].get(company.id, set())

    student_skill_ids = _names_to_ids(row.pre_skills, idx["skill_id_by_name"])
    student_tool_ids = _names_to_ids(row.pre_tools, idx["tool_id_by_name"])

    skill_overlap = (
        len(student_skill_ids & company_skill_ids) / len(company_skill_ids)
        if company_skill_ids else 0.0
    )
    tool_overlap = (
        len(student_tool_ids & company_tool_ids) / len(company_tool_ids)
        if company_tool_ids else 0.0
    )
    # Historical rows don't carry free-text skills; mirror the recommender.
    free_text_match = 0.0

    similarity_score = _clamp(
        0.7 * skill_overlap + 0.2 * tool_overlap + 0.1 * free_text_match
    )

    if company_dept_ids:
        department_fit_score = 1.0 if row.department_id in company_dept_ids else 0.0
    else:
        department_fit_score = _clamp(
            idx["dept_industry_weight"].get((row.department_id, company.industry_id), 0.0)
        )

    industry_score = _clamp(
        idx["dept_industry_weight"].get(
            (row.department_id, company.industry_id),
            0.5,
        )
    )

    location_score = 0.5  # neutral , historical rows have no preferred city

    return [
        similarity_score,
        skill_overlap,
        tool_overlap,
        free_text_match,
        department_fit_score,
        industry_score,
        location_score,
        1.0 if company.verified else 0.0,
        1.0 if company_dept_ids else 0.0,
        1.0 if company.city_id is not None else 0.0,
    ]


# -----------------------------------------------------------------------------
# Metric helpers , keeps the training driver below readable.
# -----------------------------------------------------------------------------

def _compute_metrics(y_true, y_pred, y_score=None) -> dict:
    metrics = {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, zero_division=0)),
    }
    if y_score is not None and len(set(y_true)) == 2:
        try:
            metrics["roc_auc"] = float(roc_auc_score(y_true, y_score))
        except ValueError:
            metrics["roc_auc"] = None
    return metrics


def _build_logistic_regression() -> Pipeline:
    """Wrapped in StandardScaler , LR is scale-sensitive, the RF isn't.
    Wrapping the LR in a Pipeline keeps inference simple later: the saved
    object scales the features itself before predicting."""
    return Pipeline([
        ("scaler", StandardScaler()),
        # n_jobs is intentionally unset here , sklearn deprecated it on
        # LogisticRegression in 1.8 and the parameter has no effect on the
        # solvers we use.
        ("clf", LogisticRegression(
            max_iter=2000,
            random_state=42,
        )),
    ])


def _build_random_forest() -> RandomForestClassifier:
    return RandomForestClassifier(
        n_estimators=500,
        max_depth=None,
        min_samples_leaf=2,
        min_samples_split=4,
        n_jobs=-1,
        random_state=42,
    )


# -----------------------------------------------------------------------------
# Training driver , trains LR + RF, compares, persists the winner.
# -----------------------------------------------------------------------------

def train_model() -> dict:
    """Run the full training pipeline and return the metrics dict that
    gets written to disk. Returning it (rather than just printing) makes
    the admin retrain endpoint trivial."""
    random.seed(42)
    db = SessionLocal()

    try:
        placements = db.query(HistoricalPlacement).all()
        if not placements:
            raise RuntimeError(
                "historical_placements is empty. Run "
                "`python -m app.scripts.build_dataset` first."
            )

        idx = _build_company_indexes(db)

        dataset_x: List[List[float]] = []
        dataset_y: List[int] = []
        dropped = 0

        for placement in placements:
            features = _engineer_features(placement, idx)
            if features is None:
                dropped += 1
                continue
            dataset_x.append(features)
            dataset_y.append(1 if placement.success_label else 0)

        if len(set(dataset_y)) < 2:
            raise RuntimeError(
                "Training labels are all one class. Cannot train a binary classifier."
            )

        x_train, x_test, y_train, y_test = train_test_split(
            dataset_x, dataset_y,
            test_size=0.2,
            random_state=42,
            stratify=dataset_y,
        )

        # ---------------------------------------------------------------
        # Train Logistic Regression baseline.
        # ---------------------------------------------------------------
        lr = _build_logistic_regression()
        lr.fit(x_train, y_train)
        lr_pred = lr.predict(x_test)
        try:
            lr_proba = lr.predict_proba(x_test)[:, 1]
        except Exception:
            lr_proba = None
        lr_metrics = _compute_metrics(y_test, lr_pred, lr_proba)

        # Cross-validation for LR (5-fold, F1).
        lr_cv_scores = cross_val_score(
            _build_logistic_regression(), dataset_x, dataset_y,
            cv=5, scoring="f1", n_jobs=-1,
        )
        lr_metrics["cv_f1_mean"] = float(lr_cv_scores.mean())
        lr_metrics["cv_f1_std"] = float(lr_cv_scores.std())

        # ---------------------------------------------------------------
        # Train Random Forest.
        # ---------------------------------------------------------------
        rf = _build_random_forest()
        rf.fit(x_train, y_train)
        rf_pred = rf.predict(x_test)
        try:
            rf_proba = rf.predict_proba(x_test)[:, 1]
        except Exception:
            rf_proba = None
        rf_metrics = _compute_metrics(y_test, rf_pred, rf_proba)

        rf_cv_scores = cross_val_score(
            _build_random_forest(), dataset_x, dataset_y,
            cv=5, scoring="f1", n_jobs=-1,
        )
        rf_metrics["cv_f1_mean"] = float(rf_cv_scores.mean())
        rf_metrics["cv_f1_std"] = float(rf_cv_scores.std())

        # Feature importance from the RF , the LR equivalent is the
        # coefficient vector, which we also save (post-scaling so magnitudes
        # are comparable across features).
        feature_importance_rf = dict(zip(
            FEATURE_NAMES,
            [float(v) for v in rf.feature_importances_],
        ))
        try:
            lr_coefs = lr.named_steps["clf"].coef_[0].tolist()
            feature_importance_lr = dict(zip(FEATURE_NAMES, [float(v) for v in lr_coefs]))
        except Exception:
            feature_importance_lr = {}

        # ---------------------------------------------------------------
        # Pick a winner , higher F1 on the held-out test set.
        # ---------------------------------------------------------------
        if rf_metrics["f1"] >= lr_metrics["f1"]:
            chosen_model = rf
            chosen_name = "random_forest"
        else:
            chosen_model = lr
            chosen_name = "logistic_regression"

        # ---------------------------------------------------------------
        # Persist the model + sidecar metrics.
        # ---------------------------------------------------------------
        if RECOMMENDATION_MODEL_PATH is None:
            raise RuntimeError("RECOMMENDATION_MODEL_PATH is not configured")

        model_path = Path(RECOMMENDATION_MODEL_PATH)
        model_path.parent.mkdir(parents=True, exist_ok=True)

        trained_at = datetime.now(timezone.utc).isoformat()
        payload = {
            "model": chosen_model,
            "model_name": chosen_name,
            "feature_names": FEATURE_NAMES,
            "metrics": rf_metrics if chosen_name == "random_forest" else lr_metrics,
            "trained_at": trained_at,
            "samples": len(dataset_x),
        }
        with model_path.open("wb") as fh:
            pickle.dump(payload, fh)

        metrics_blob = {
            "chosen_model": chosen_name,
            "trained_at": trained_at,
            "samples_total": len(dataset_x),
            "samples_dropped_unresolved_company": dropped,
            "class_distribution": dict(Counter(dataset_y)),
            "random_forest": {**rf_metrics, "feature_importance": feature_importance_rf},
            "logistic_regression": {**lr_metrics, "feature_importance": feature_importance_lr},
        }
        metrics_path = model_path.with_name("metrics.json")
        with metrics_path.open("w", encoding="utf-8") as fh:
            json.dump(metrics_blob, fh, indent=2)

        # ---------------------------------------------------------------
        # Pretty-print to stdout so a human watching gets a clean summary.
        # ---------------------------------------------------------------
        print("Training complete.")
        print(f"  saved model:   {model_path}")
        print(f"  saved metrics: {metrics_path}")
        print(f"  chosen model:  {chosen_name}")
        print(f"  samples:       {len(dataset_x)} (dropped {dropped})")
        print()
        print(f"  --- Logistic Regression (baseline) ---")
        print(f"    accuracy:   {lr_metrics['accuracy']:.4f}")
        print(f"    precision:  {lr_metrics['precision']:.4f}")
        print(f"    recall:     {lr_metrics['recall']:.4f}")
        print(f"    f1:         {lr_metrics['f1']:.4f}")
        if lr_metrics.get("roc_auc") is not None:
            print(f"    roc-auc:    {lr_metrics['roc_auc']:.4f}")
        print(f"    cv f1 mean: {lr_metrics['cv_f1_mean']:.4f} "
              f"(std {lr_metrics['cv_f1_std']:.4f})")
        print()
        print(f"  --- Random Forest ---")
        print(f"    accuracy:   {rf_metrics['accuracy']:.4f}")
        print(f"    precision:  {rf_metrics['precision']:.4f}")
        print(f"    recall:     {rf_metrics['recall']:.4f}")
        print(f"    f1:         {rf_metrics['f1']:.4f}")
        if rf_metrics.get("roc_auc") is not None:
            print(f"    roc-auc:    {rf_metrics['roc_auc']:.4f}")
        print(f"    cv f1 mean: {rf_metrics['cv_f1_mean']:.4f} "
              f"(std {rf_metrics['cv_f1_std']:.4f})")
    finally:
        db.close()


if __name__ == "__main__":
    train_model()

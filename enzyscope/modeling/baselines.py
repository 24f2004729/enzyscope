"""
Predictive baselines and cross-validation evaluation.
Enforces leakage prevention: scaling and preprocessing are strictly fit on training folds only.
Zero claims of generalization without verified test performance.
"""

from typing import Dict, List, Optional
import numpy as np
from pydantic import BaseModel, Field
from sklearn.dummy import DummyRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold
from sklearn.preprocessing import StandardScaler

from enzyscope.modeling.datasets import ModelDataset


class ModelEvaluationResult(BaseModel):
    model_name: str
    target_assay_id: str
    target_units: str
    n_samples: int
    n_features: int
    n_folds: int
    mae: float
    rmse: float
    r2: float
    dummy_baseline_mae: float
    dummy_baseline_rmse: float
    improvement_over_baseline_pct: float
    is_generalizable: bool
    warnings: List[str] = Field(default_factory=list)


def evaluate_ridge_baseline(
    dataset: ModelDataset,
    n_splits: int = 4,
    random_seed: int = 42,
) -> ModelEvaluationResult:
    """
    Evaluates Ridge regression against a Mean Dummy baseline using K-fold CV.
    Scales features strictly inside training splits to prevent data leakage.
    """
    X = np.array(dataset.X, dtype=float)
    y = np.array(dataset.y, dtype=float)
    n = len(y)

    actual_splits = min(n_splits, n)
    kf = KFold(n_splits=actual_splits, shuffle=True, random_state=random_seed)

    y_true_all: List[float] = []
    y_pred_ridge: List[float] = []
    y_pred_dummy: List[float] = []

    for train_idx, val_idx in kf.split(X):
        X_train, X_val = X[train_idx], X[val_idx]
        y_train, y_val = y[train_idx], y[val_idx]

        # 1. Dummy baseline
        dummy = DummyRegressor(strategy="mean")
        dummy.fit(X_train, y_train)
        pred_dummy = dummy.predict(X_val)

        # 2. Preprocess inside fold (StandardScaler)
        scaler = StandardScaler()
        X_train_scaled = scaler.fit_transform(X_train)
        X_val_scaled = scaler.transform(X_val)

        # 3. Ridge regression
        model = Ridge(alpha=1.0)
        model.fit(X_train_scaled, y_train)
        pred_ridge = model.predict(X_val_scaled)

        y_true_all.extend(y_val)
        y_pred_ridge.extend(pred_ridge)
        y_pred_dummy.extend(pred_dummy)

    y_true_arr = np.array(y_true_all)
    y_ridge_arr = np.array(y_pred_ridge)
    y_dummy_arr = np.array(y_pred_dummy)

    mae_ridge = float(mean_absolute_error(y_true_arr, y_ridge_arr))
    rmse_ridge = float(np.sqrt(mean_squared_error(y_true_arr, y_ridge_arr)))
    r2_ridge = float(r2_score(y_true_arr, y_ridge_arr)) if len(y_true_arr) > 2 else 0.0

    mae_dummy = float(mean_absolute_error(y_true_arr, y_dummy_arr))
    rmse_dummy = float(np.sqrt(mean_squared_error(y_true_arr, y_dummy_arr)))

    improvement = ((mae_dummy - mae_ridge) / mae_dummy * 100.0) if mae_dummy > 1e-9 else 0.0

    warnings: List[str] = []
    if n < 15:
        warnings.append(
            f"Small sample size (n={n}). Cross-validation error estimates have high variance."
        )
    if r2_ridge < 0.1:
        warnings.append(
            "Model R² <= 0.10: Sequence descriptors alone explain negligible variation in measured target."
        )

    is_gen = r2_ridge > 0.3 and improvement > 15.0 and n >= 15

    return ModelEvaluationResult(
        model_name="L2-Regularized Linear Model (Ridge)",
        target_assay_id=dataset.target_assay_id,
        target_units=dataset.target_units,
        n_samples=n,
        n_features=X.shape[1],
        n_folds=actual_splits,
        mae=round(mae_ridge, 3),
        rmse=round(rmse_ridge, 3),
        r2=round(r2_ridge, 3),
        dummy_baseline_mae=round(mae_dummy, 3),
        dummy_baseline_rmse=round(rmse_dummy, 3),
        improvement_over_baseline_pct=round(improvement, 1),
        is_generalizable=is_gen,
        warnings=warnings,
    )

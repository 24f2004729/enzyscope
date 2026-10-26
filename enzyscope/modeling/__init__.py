"""
Machine learning modeling and evaluation module.
"""

from enzyscope.modeling.baselines import (
    ModelEvaluationResult,
    evaluate_ridge_baseline,
)
from enzyscope.modeling.datasets import (
    ModelDataset,
    prepare_sequence_activity_dataset,
)

__all__ = [
    "ModelEvaluationResult",
    "evaluate_ridge_baseline",
    "ModelDataset",
    "prepare_sequence_activity_dataset",
]

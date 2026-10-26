"""
Multiple testing corrections for screening experiments.
Implements Benjamini-Hochberg (FDR) and Bonferroni procedures.
"""

from typing import List, Tuple
import numpy as np


def adjust_pvalues_bh(p_values: List[float]) -> List[float]:
    """
    Benjamini-Hochberg false discovery rate (FDR) adjustment.
    Ensures monotonic q-values.
    """
    n = len(p_values)
    if n == 0:
        return []

    p_arr = np.array(p_values, dtype=float)
    order = np.argsort(p_arr)
    ranks = np.empty(n, int)
    ranks[order] = np.arange(1, n + 1)

    # q_i = p_i * n / rank
    q_vals = p_arr * n / ranks
    # Ensure monotonicity from right to left
    sorted_order = np.argsort(p_arr)[::-1]
    min_q = 1.0
    adjusted = np.empty(n, dtype=float)
    for idx in sorted_order:
        min_q = min(min_q, q_vals[idx])
        adjusted[idx] = min(min_q, 1.0)

    return [float(q) for q in adjusted]


def adjust_pvalues_bonferroni(p_values: List[float]) -> List[float]:
    """Bonferroni family-wise error rate correction."""
    n = len(p_values)
    return [min(1.0, float(p * n)) for p in p_values]

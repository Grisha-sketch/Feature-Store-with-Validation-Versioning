import numpy as np
import pandas as pd
from scipy import stats
from typing import Dict, List, Any


class DriftDetector:
    """
    Detects statistical drift between two versions of feature data.
    Uses the Kolmogorov-Smirnov (KS) test to compare distributions.

    What is drift?
    - Version 1 average age: 30
    - Version 2 average age: 55
    - The distribution has shifted — this is drift.
    - Drift means your model may no longer be accurate on new data.
    """

    def __init__(self, p_value_threshold: float = 0.05):
        self.p_value_threshold = p_value_threshold

    def detect(
        self,
        baseline_data: List[Dict[str, Any]],
        current_data: List[Dict[str, Any]]
    ) -> Dict:
        baseline_df = pd.DataFrame(baseline_data)
        current_df = pd.DataFrame(current_data)

        results = {
            "drifted_features": [],
            "stable_features": [],
            "feature_details": {},
            "drift_detected": False
        }

        numeric_cols = baseline_df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            if col not in current_df.columns:
                continue

            baseline_col = baseline_df[col].dropna()
            current_col = current_df[col].dropna()

            if len(baseline_col) < 2 or len(current_col) < 2:
                continue

            ks_stat, p_value = stats.ks_2samp(baseline_col, current_col)

            feature_result = {
                "ks_statistic": round(float(ks_stat), 4),
                "p_value": round(float(p_value), 4),
                "baseline_mean": round(float(baseline_col.mean()), 4),
                "current_mean": round(float(current_col.mean()), 4),
                "baseline_std": round(float(baseline_col.std()), 4),
                "current_std": round(float(current_col.std()), 4),
                "drift_detected": bool(p_value < self.p_value_threshold)
            }

            results["feature_details"][col] = feature_result

            if p_value < self.p_value_threshold:
                results["drifted_features"].append(col)
                results["drift_detected"] = True
            else:
                results["stable_features"].append(col)

        return results


# Single shared instance
drift_detector = DriftDetector()
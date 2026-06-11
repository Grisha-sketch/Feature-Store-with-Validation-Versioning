import numpy as np
import pandas as pd
from typing import Any, Dict, List
from app.core.schema_registry import schema_registry


class FeatureValidator:
    """
    Validates incoming feature data for:
    - Schema compliance (correct features and types)
    - Missing values (None, NaN, empty)
    - Outliers (values beyond 3 standard deviations)
    """

    def validate(self, feature_set_name: str, data: List[Dict[str, Any]]) -> Dict:
        """
        Run full validation on a list of feature records.
        Returns a detailed validation result dictionary.
        """
        results = {
            "total_records": len(data),
            "schema_errors": [],
            "missing_values": {},
            "outliers": {},
            "outlier_count": 0,
            "missing_value_count": 0,
            "status": "passed"
        }

        # ── Step 1: Schema Validation ─────────────────────────────────────────
        for i, record in enumerate(data):
            errors = schema_registry.validate_record(feature_set_name, record)
            if errors:
                results["schema_errors"].append({
                    "record_index": i,
                    "errors": errors
                })

        if results["schema_errors"]:
            results["status"] = "failed"

        # ── Step 2: Convert to DataFrame for analysis ─────────────────────────
        df = pd.DataFrame(data)

        # ── Step 3: Missing Value Detection ───────────────────────────────────
        missing = df.isnull().sum()
        for feature, count in missing.items():
            if count > 0:
                results["missing_values"][feature] = int(count)
                results["missing_value_count"] += int(count)

        if results["missing_value_count"] > 0:
            results["status"] = "failed"

        # ── Step 4: Outlier Detection (Z-score method) ────────────────────────
        numeric_cols = df.select_dtypes(include=[np.number]).columns

        for col in numeric_cols:
            col_data = df[col].dropna()
            if len(col_data) < 2:
                continue

            mean = col_data.mean()
            std = col_data.std()

            if std == 0:
                continue

            # Flag values beyond 3 standard deviations as outliers
            z_scores = np.abs((col_data - mean) / std)
            outlier_indices = z_scores[z_scores > 3].index.tolist()

            if outlier_indices:
                results["outliers"][col] = {
                    "count": len(outlier_indices),
                    "indices": outlier_indices
                }
                results["outlier_count"] += len(outlier_indices)

        if results["outlier_count"] > 0:
            results["status"] = "failed"

        return results


# Single shared instance
validator = FeatureValidator()
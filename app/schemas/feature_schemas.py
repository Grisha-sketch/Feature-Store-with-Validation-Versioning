from pydantic import BaseModel
from typing import Any, Dict, List, Optional
from datetime import datetime


# ── Feature Set Schemas ───────────────────────────────────────────────────────

class FeatureSetCreate(BaseModel):
    """Schema for creating a new feature set."""
    name: str                           # e.g. "customer_features"
    description: Optional[str] = None  # optional description
    schema: Dict[str, str]             # e.g. {"age": "float", "income": "float"}


class FeatureSetResponse(BaseModel):
    """Schema for returning a feature set."""
    id: int
    name: str
    description: Optional[str]
    schema: Dict[str, str]
    created_at: datetime

    class Config:
        from_attributes = True          # allows SQLAlchemy models to be serialized


# ── Feature Record Schemas ────────────────────────────────────────────────────

class FeatureRecordCreate(BaseModel):
    """Schema for submitting new feature data."""
    feature_set_name: str              # which feature set this belongs to
    data: List[Dict[str, Any]]         # list of feature rows
                                       # e.g. [{"age": 25, "income": 50000}]


class FeatureRecordResponse(BaseModel):
    """Schema for returning a stored feature record."""
    id: int
    feature_set_name: str
    version: int
    data: List[Dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True


# ── Validation Schemas ────────────────────────────────────────────────────────

class ValidationReportResponse(BaseModel):
    """Schema for returning a validation report."""
    id: int
    feature_set_name: str
    version: int
    total_records: int
    missing_value_count: int
    outlier_count: int
    drift_detected: str
    status: str                        # "passed" or "failed"
    details: Optional[Dict[str, Any]]
    created_at: datetime

    class Config:
        from_attributes = True


# ── Drift Detection Schema ────────────────────────────────────────────────────

class DriftCheckRequest(BaseModel):
    """Schema for requesting drift detection between two versions."""
    feature_set_name: str
    baseline_version: int              # version to compare against
    current_version: int               # version to check for drift
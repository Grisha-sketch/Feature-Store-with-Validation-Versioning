from sqlalchemy import Column, Integer, String, Float, DateTime, JSON, Text
from sqlalchemy.sql import func
from app.db.database import Base


class FeatureSet(Base):
    """
    Stores a collection of features under a named feature set.
    Example: 'customer_features', 'transaction_features'
    """
    __tablename__ = "feature_sets"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, nullable=False)        # e.g. "customer_features"
    description = Column(Text, nullable=True)                 # optional description
    schema = Column(JSON, nullable=False)                     # expected feature schema
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class FeatureRecord(Base):
    """
    Stores individual feature data entries.
    Each row is one snapshot of feature values for a feature set version.
    """
    __tablename__ = "feature_records"

    id = Column(Integer, primary_key=True, index=True)
    feature_set_name = Column(String, nullable=False)         # links to FeatureSet.name
    version = Column(Integer, nullable=False)                 # version number e.g. 1, 2, 3
    data = Column(JSON, nullable=False)                       # actual feature values as JSON
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ValidationReport(Base):
    """
    Stores validation results for each feature record submission.
    Tracks missing values, outliers, drift, and overall pass/fail status.
    """
    __tablename__ = "validation_reports"

    id = Column(Integer, primary_key=True, index=True)
    feature_set_name = Column(String, nullable=False)
    version = Column(Integer, nullable=False)
    total_records = Column(Integer, nullable=False)
    missing_value_count = Column(Integer, default=0)          # how many missing values found
    outlier_count = Column(Integer, default=0)                # how many outliers detected
    drift_detected = Column(String, default="none")           # which features drifted
    status = Column(String, nullable=False)                   # "passed" or "failed"
    details = Column(JSON, nullable=True)                     # full breakdown as JSON
    created_at = Column(DateTime(timezone=True), server_default=func.now())
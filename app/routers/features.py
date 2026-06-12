from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import FeatureSet, FeatureRecord
from app.core.schema_registry import schema_registry
from app.core.validator import validator
from app.core.versioning import version_manager
from app.db.models import ValidationReport
from app.schemas.feature_schemas import (
    FeatureSetCreate,
    FeatureSetResponse,
    FeatureRecordCreate,
    FeatureRecordResponse
)

router = APIRouter(prefix="/features", tags=["Features"])


@router.post("/create-set")
def create_feature_set(request: FeatureSetCreate, db: Session = Depends(get_db)):
    """
    Create a new feature set with a defined schema.
    The schema defines what features are expected and their types.
    """
    # Check if feature set already exists
    existing = db.query(FeatureSet).filter(FeatureSet.name == request.name).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Feature set '{request.name}' already exists."
        )

    # Register schema in memory
    try:
        schema_registry.register(request.name, request.schema)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Save feature set to database
    feature_set = FeatureSet(
        name=request.name,
        description=request.description,
        schema=request.schema
    )
    db.add(feature_set)
    db.commit()
    db.refresh(feature_set)

    return {
        "message": f"Feature set '{request.name}' created successfully.",
        "schema": request.schema
    }


@router.post("/store")
def store_features(request: FeatureRecordCreate, db: Session = Depends(get_db)):
    """
    Store new feature data for a registered feature set.
    Automatically validates and assigns the next version number.
    """
    # Check feature set exists
    feature_set = db.query(FeatureSet).filter(
        FeatureSet.name == request.feature_set_name
    ).first()

    if not feature_set:
        raise HTTPException(
            status_code=404,
            detail=f"Feature set '{request.feature_set_name}' not found. Create it first."
        )

    # Load schema into registry if not already loaded (e.g. after restart)
    if not schema_registry.exists(request.feature_set_name):
        schema_registry.register(request.feature_set_name, feature_set.schema)

    # Get next version number
    version = version_manager.get_next_version(request.feature_set_name, db)

    # Run validation
    validation_result = validator.validate(request.feature_set_name, request.data)

    # Save feature record to database
    record = FeatureRecord(
        feature_set_name=request.feature_set_name,
        version=version,
        data=request.data
    )
    db.add(record)

    # Save validation report to database
    report = ValidationReport(
        feature_set_name=request.feature_set_name,
        version=version,
        total_records=validation_result["total_records"],
        missing_value_count=validation_result["missing_value_count"],
        outlier_count=validation_result["outlier_count"],
        drift_detected=", ".join(validation_result.get("drifted_features", [])) or "none",
        status=validation_result["status"],
        details=validation_result
    )
    db.add(report)
    db.commit()
    db.refresh(record)

    return {
        "message": f"Features stored successfully.",
        "feature_set_name": request.feature_set_name,
        "version": version,
        "validation_status": validation_result["status"],
        "missing_value_count": validation_result["missing_value_count"],
        "outlier_count": validation_result["outlier_count"]
    }


@router.get("/list-sets")
def list_feature_sets(db: Session = Depends(get_db)):
    """
    List all registered feature sets.
    """
    feature_sets = db.query(FeatureSet).all()
    if not feature_sets:
        return {"message": "No feature sets registered yet.", "feature_sets": []}

    return {
        "feature_sets": [
            {
                "name": fs.name,
                "description": fs.description,
                "schema": fs.schema,
                "created_at": fs.created_at
            }
            for fs in feature_sets
        ]
    }


@router.get("/retrieve/{feature_set_name}/{version}")
def retrieve_features(feature_set_name: str, version: int, db: Session = Depends(get_db)):
    """
    Retrieve a specific version of feature data.
    """
    record = db.query(FeatureRecord).filter(
        FeatureRecord.feature_set_name == feature_set_name,
        FeatureRecord.version == version
    ).first()

    if not record:
        raise HTTPException(
            status_code=404,
            detail=f"Version {version} of '{feature_set_name}' not found."
        )

    return {
        "feature_set_name": feature_set_name,
        "version": version,
        "total_records": len(record.data),
        "data": record.data,
        "created_at": record.created_at
    }


@router.get("/versions/{feature_set_name}")
def list_versions(feature_set_name: str, db: Session = Depends(get_db)):
    """
    List all available versions for a feature set.
    """
    versions = version_manager.list_versions(feature_set_name, db)

    if not versions:
        raise HTTPException(
            status_code=404,
            detail=f"No versions found for '{feature_set_name}'."
        )

    return {
        "feature_set_name": feature_set_name,
        "versions": versions,
        "latest_version": max(versions)
    }
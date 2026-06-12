from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session
from app.db.database import get_db
from app.db.models import FeatureRecord, ValidationReport
from app.core.drift_detector import drift_detector
from app.reports.generator import report_generator
from app.schemas.feature_schemas import DriftCheckRequest

router = APIRouter(prefix="/validation", tags=["Validation"])


@router.get("/report/{feature_set_name}/{version}")
def get_validation_report(
    feature_set_name: str,
    version: int,
    db: Session = Depends(get_db)
):
    """
    Get the validation report for a specific feature set version.
    Returns missing values, outliers, schema errors, and pass/fail status.
    """
    report = db.query(ValidationReport).filter(
        ValidationReport.feature_set_name == feature_set_name,
        ValidationReport.version == version
    ).first()

    if not report:
        raise HTTPException(
            status_code=404,
            detail=f"No validation report found for '{feature_set_name}' version {version}."
        )

    return {
        "feature_set_name": report.feature_set_name,
        "version": report.version,
        "total_records": report.total_records,
        "missing_value_count": report.missing_value_count,
        "outlier_count": report.outlier_count,
        "drift_detected": report.drift_detected,
        "status": report.status,
        "details": report.details,
        "created_at": report.created_at
    }


@router.get("/reports/{feature_set_name}")
def list_validation_reports(
    feature_set_name: str,
    db: Session = Depends(get_db)
):
    """
    List all validation reports for a feature set across all versions.
    """
    reports = db.query(ValidationReport).filter(
        ValidationReport.feature_set_name == feature_set_name
    ).order_by(ValidationReport.version.asc()).all()

    if not reports:
        raise HTTPException(
            status_code=404,
            detail=f"No validation reports found for '{feature_set_name}'."
        )

    return {
        "feature_set_name": feature_set_name,
        "reports": [
            {
                "version": r.version,
                "total_records": r.total_records,
                "missing_value_count": r.missing_value_count,
                "outlier_count": r.outlier_count,
                "status": r.status,
                "created_at": r.created_at
            }
            for r in reports
        ]
    }


@router.post("/drift-check")
def check_drift(request: DriftCheckRequest, db: Session = Depends(get_db)):
    """
    Run drift detection between two versions of a feature set.
    Uses the Kolmogorov-Smirnov test to detect distribution shifts.
    """
    # Get baseline version data
    baseline_record = db.query(FeatureRecord).filter(
        FeatureRecord.feature_set_name == request.feature_set_name,
        FeatureRecord.version == request.baseline_version
    ).first()

    if not baseline_record:
        raise HTTPException(
            status_code=404,
            detail=f"Baseline version {request.baseline_version} not found."
        )

    # Get current version data
    current_record = db.query(FeatureRecord).filter(
        FeatureRecord.feature_set_name == request.feature_set_name,
        FeatureRecord.version == request.current_version
    ).first()

    if not current_record:
        raise HTTPException(
            status_code=404,
            detail=f"Current version {request.current_version} not found."
        )

    # Run drift detection
    drift_result = drift_detector.detect(
        baseline_data=baseline_record.data,
        current_data=current_record.data
    )

    return {
        "feature_set_name": request.feature_set_name,
        "baseline_version": request.baseline_version,
        "current_version": request.current_version,
        "drift_detected": drift_result["drift_detected"],
        "drifted_features": drift_result["drifted_features"],
        "stable_features": drift_result["stable_features"],
        "feature_details": drift_result["feature_details"]
    }


@router.get("/html-report/{feature_set_name}/{version}", response_class=HTMLResponse)
def get_html_report(
    feature_set_name: str,
    version: int,
    db: Session = Depends(get_db)
):
    """
    Generate and return a full HTML validation report.
    Open this endpoint in a browser to see a formatted report.
    """
    # Get validation report
    report = db.query(ValidationReport).filter(
        ValidationReport.feature_set_name == feature_set_name,
        ValidationReport.version == version
    ).first()

    if not report:
        raise HTTPException(
            status_code=404,
            detail=f"No validation report found for '{feature_set_name}' version {version}."
        )

    # Generate HTML
    html_content = report_generator.generate(
        feature_set_name=feature_set_name,
        version=version,
        validation_result=report.details or {},
        drift_result=None
    )

    # Save report to disk
    report_generator.save(html_content, feature_set_name, version)

    return HTMLResponse(content=html_content)
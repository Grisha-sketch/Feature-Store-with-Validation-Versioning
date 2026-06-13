import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.db.database import get_db, Base

# ── Test Database Setup ───────────────────────────────────────────────────────
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test_validation.db"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
Base.metadata.create_all(bind=engine)

client = TestClient(app)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def reset_db():
    """Reset database before each test."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


def create_and_store(feature_set_name: str, data: list):
    """Helper to create feature set and store data."""
    client.post("/features/create-set", json={
        "name": feature_set_name,
        "description": "Test",
        "schema": {"age": "float", "income": "float"}
    })
    return client.post("/features/store", json={
        "feature_set_name": feature_set_name,
        "data": data
    })


# ── Validation Report Tests ───────────────────────────────────────────────────

def test_get_validation_report():
    create_and_store("val_features", [
        {"age": 25.0, "income": 50000.0},
        {"age": 30.0, "income": 60000.0}
    ])

    response = client.get("/validation/report/val_features/1")
    assert response.status_code == 200
    data = response.json()
    assert data["feature_set_name"] == "val_features"
    assert data["version"] == 1
    assert "status" in data
    assert "missing_value_count" in data
    assert "outlier_count" in data


def test_validation_report_not_found():
    response = client.get("/validation/report/nonexistent/99")
    assert response.status_code == 404


def test_list_validation_reports():
    create_and_store("val_features", [{"age": 25.0, "income": 50000.0}])
    create_and_store("val_features", [{"age": 30.0, "income": 60000.0}])

    response = client.get("/validation/reports/val_features")
    assert response.status_code == 200
    reports = response.json()["reports"]
    assert len(reports) == 2
    assert reports[0]["version"] == 1
    assert reports[1]["version"] == 2


def test_validation_detects_missing_values():
    """Test that missing values are detected and status is failed."""
    create_and_store("val_features", [
        {"age": 25.0, "income": None},   # income is None = missing
        {"age": 30.0, "income": 60000.0}
    ])

    response = client.get("/validation/report/val_features/1")
    assert response.status_code == 200
    data = response.json()
    assert data["missing_value_count"] > 0
    assert data["status"] == "failed"


def test_validation_detects_outliers():
    """Test that extreme outliers are detected."""
    create_and_store("val_features", [
        {"age": 25.0, "income": 50000.0},
        {"age": 30.0, "income": 60000.0},
        {"age": 35.0, "income": 70000.0},
        {"age": 28.0, "income": 55000.0},
        {"age": 32.0, "income": 65000.0},
        {"age": 28.0, "income": 55000.0},
        {"age": 31.0, "income": 62000.0},
        {"age": 33.0, "income": 68000.0},
        {"age": 27.0, "income": 53000.0},
        {"age": 999.0, "income": 50000.0},  # extreme outlier in age
    ])

    response = client.get("/validation/report/val_features/1")
    assert response.status_code == 200
    data = response.json()
    assert data["outlier_count"] > 0


def test_validation_passes_clean_data():
    """Test that clean data passes validation."""
    create_and_store("val_features", [
        {"age": 25.0, "income": 50000.0},
        {"age": 30.0, "income": 60000.0},
        {"age": 35.0, "income": 70000.0}
    ])

    response = client.get("/validation/report/val_features/1")
    assert response.status_code == 200
    assert response.json()["status"] == "passed"


# ── Drift Detection Tests ─────────────────────────────────────────────────────

def test_drift_check_no_drift():
    """Test drift detection when distributions are similar."""
    # Store two versions with similar data
    create_and_store("drift_features", [
        {"age": 25.0, "income": 50000.0},
        {"age": 30.0, "income": 60000.0},
        {"age": 35.0, "income": 70000.0},
        {"age": 28.0, "income": 55000.0},
        {"age": 32.0, "income": 65000.0}
    ])
    client.post("/features/store", json={
        "feature_set_name": "drift_features",
        "data": [
            {"age": 26.0, "income": 51000.0},
            {"age": 31.0, "income": 61000.0},
            {"age": 36.0, "income": 71000.0},
            {"age": 29.0, "income": 56000.0},
            {"age": 33.0, "income": 66000.0}
        ]
    })

    response = client.post("/validation/drift-check", json={
        "feature_set_name": "drift_features",
        "baseline_version": 1,
        "current_version": 2
    })
    assert response.status_code == 200
    assert "drift_detected" in response.json()


def test_drift_check_with_drift():
    """Test drift detection when distributions are very different."""
    create_and_store("drift_features", [
        {"age": 25.0, "income": 50000.0},
        {"age": 26.0, "income": 51000.0},
        {"age": 27.0, "income": 52000.0},
        {"age": 28.0, "income": 53000.0},
        {"age": 29.0, "income": 54000.0}
    ])
    client.post("/features/store", json={
        "feature_set_name": "drift_features",
        "data": [
            {"age": 75.0, "income": 150000.0},
            {"age": 80.0, "income": 160000.0},
            {"age": 85.0, "income": 170000.0},
            {"age": 90.0, "income": 180000.0},
            {"age": 95.0, "income": 190000.0}
        ]
    })

    response = client.post("/validation/drift-check", json={
        "feature_set_name": "drift_features",
        "baseline_version": 1,
        "current_version": 2
    })
    assert response.status_code == 200
    assert response.json()["drift_detected"] is True


def test_drift_check_version_not_found():
    create_and_store("drift_features", [
        {"age": 25.0, "income": 50000.0}
    ])
    response = client.post("/validation/drift-check", json={
        "feature_set_name": "drift_features",
        "baseline_version": 1,
        "current_version": 99
    })
    assert response.status_code == 404
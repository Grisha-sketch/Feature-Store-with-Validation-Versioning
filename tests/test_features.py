import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.db.database import get_db, Base

# ── Test Database Setup ───────────────────────────────────────────────────────
# Uses SQLite in memory for testing — no PostgreSQL needed for tests
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///./test.db"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    """Replace PostgreSQL with SQLite for testing."""
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


# Override the database dependency
app.dependency_overrides[get_db] = override_get_db

# Create test tables
Base.metadata.create_all(bind=engine)

client = TestClient(app)


# ── Fixtures ──────────────────────────────────────────────────────────────────

@pytest.fixture(autouse=True)
def reset_db():
    """Reset database before each test."""
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)


# ── Tests ─────────────────────────────────────────────────────────────────────

def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert "running" in response.json()["message"]


def test_create_feature_set():
    response = client.post("/features/create-set", json={
        "name": "test_features",
        "description": "Test feature set",
        "schema": {
            "age": "float",
            "income": "float"
        }
    })
    assert response.status_code == 200
    assert "created successfully" in response.json()["message"]


def test_create_duplicate_feature_set():
    client.post("/features/create-set", json={
        "name": "test_features",
        "description": "Test feature set",
        "schema": {"age": "float", "income": "float"}
    })
    response = client.post("/features/create-set", json={
        "name": "test_features",
        "description": "Duplicate",
        "schema": {"age": "float"}
    })
    assert response.status_code == 400


def test_store_features():
    # Create feature set first
    client.post("/features/create-set", json={
        "name": "test_features",
        "description": "Test",
        "schema": {"age": "float", "income": "float"}
    })

    # Store feature data
    response = client.post("/features/store", json={
        "feature_set_name": "test_features",
        "data": [
            {"age": 25.0, "income": 50000.0},
            {"age": 30.0, "income": 60000.0},
            {"age": 35.0, "income": 70000.0}
        ]
    })
    assert response.status_code == 200
    data = response.json()
    assert data["version"] == 1
    assert data["validation_status"] in ["passed", "failed"]


def test_versioning_increments():
    # Create feature set
    client.post("/features/create-set", json={
        "name": "test_features",
        "description": "Test",
        "schema": {"age": "float", "income": "float"}
    })

    # First submission
    r1 = client.post("/features/store", json={
        "feature_set_name": "test_features",
        "data": [{"age": 25.0, "income": 50000.0}]
    })

    # Second submission
    r2 = client.post("/features/store", json={
        "feature_set_name": "test_features",
        "data": [{"age": 30.0, "income": 60000.0}]
    })

    assert r1.json()["version"] == 1
    assert r2.json()["version"] == 2


def test_list_feature_sets():
    client.post("/features/create-set", json={
        "name": "test_features",
        "description": "Test",
        "schema": {"age": "float"}
    })
    response = client.get("/features/list-sets")
    assert response.status_code == 200
    assert len(response.json()["feature_sets"]) > 0


def test_retrieve_features():
    # Create and store
    client.post("/features/create-set", json={
        "name": "test_features",
        "description": "Test",
        "schema": {"age": "float", "income": "float"}
    })
    client.post("/features/store", json={
        "feature_set_name": "test_features",
        "data": [{"age": 25.0, "income": 50000.0}]
    })

    # Retrieve version 1
    response = client.get("/features/retrieve/test_features/1")
    assert response.status_code == 200
    assert response.json()["version"] == 1


def test_retrieve_nonexistent_version():
    response = client.get("/features/retrieve/test_features/99")
    assert response.status_code == 404


def test_list_versions():
    client.post("/features/create-set", json={
        "name": "test_features",
        "description": "Test",
        "schema": {"age": "float"}
    })
    client.post("/features/store", json={
        "feature_set_name": "test_features",
        "data": [{"age": 25.0}]
    })
    client.post("/features/store", json={
        "feature_set_name": "test_features",
        "data": [{"age": 30.0}]
    })

    response = client.get("/features/versions/test_features")
    assert response.status_code == 200
    assert response.json()["versions"] == [1, 2]
    assert response.json()["latest_version"] == 2
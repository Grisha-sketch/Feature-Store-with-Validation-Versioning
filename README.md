# Feature Store with Validation & Versioning

A production-grade feature store REST API built with FastAPI and PostgreSQL.
Stores ML features, validates incoming data, detects outliers, tracks versions,
detects statistical drift, and generates HTML validation reports.

---

## Tech Stack

| Tool | Purpose |
|---|---|
| FastAPI | REST API framework |
| PostgreSQL | Feature data storage |
| SQLAlchemy | Database ORM |
| Pydantic | Request/response validation |
| SciPy | Statistical drift detection (KS test) |
| Pandas + NumPy | Feature data processing |
| Jinja2 | HTML report generation |
| Docker + Docker Compose | Containerization |

---

## Project Structure

```
feature-store/
├── app/
│   ├── main.py
│   ├── routers/
│   │   ├── features.py        # store, retrieve, version features
│   │   └── validation.py      # validate, drift, report endpoints
│   ├── core/
│   │   ├── validator.py       # missing values, outliers, type checks
│   │   ├── drift_detector.py  # KS test drift detection
│   │   ├── versioning.py      # feature version management
│   │   └── schema_registry.py # feature schema enforcement
│   ├── db/
│   │   ├── database.py        # PostgreSQL connection
│   │   └── models.py          # SQLAlchemy table definitions
│   ├── reports/
│   │   ├── generator.py       # HTML report generator
│   │   └── templates/
│   │       └── report.html    # Jinja2 report template
│   └── schemas/
│       └── feature_schemas.py # Pydantic models
├── tests/
│   ├── test_features.py
│   └── test_validation.py
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

---

## Setup & Run

### Run with Docker (Recommended)

```bash
docker compose up --build
```

Starts both FastAPI and PostgreSQL together.
Visit: http://localhost:8000/docs

### Run Locally (Without Docker)

```bash
python -m venv venv
venv\Scripts\activate        # Windows
source venv/bin/activate     # Mac/Linux

pip install -r requirements.txt
uvicorn app.main:app --reload
```

---

## API Endpoints

### Features

| Method | Endpoint | Description |
|---|---|---|
| POST | /features/create-set | Create a feature set with schema |
| POST | /features/store | Store and validate feature data |
| GET | /features/list-sets | List all feature sets |
| GET | /features/retrieve/{name}/{version} | Retrieve specific version |
| GET | /features/versions/{name} | List all versions |

### Validation

| Method | Endpoint | Description |
|---|---|---|
| GET | /validation/report/{name}/{version} | Get JSON validation report |
| GET | /validation/reports/{name} | List all validation reports |
| POST | /validation/drift-check | Run drift detection between versions |
| GET | /validation/html-report/{name}/{version} | View HTML report in browser |

---

## Example Usage

### 1. Create a Feature Set

```json
POST /features/create-set
{
  "name": "customer_features",
  "description": "Customer demographic features",
  "schema": {
    "age": "float",
    "income": "float",
    "credit_score": "float"
  }
}
```

### 2. Store Feature Data (Version 1)

```json
POST /features/store
{
  "feature_set_name": "customer_features",
  "data": [
    {"age": 25.0, "income": 50000.0, "credit_score": 720.0},
    {"age": 30.0, "income": 60000.0, "credit_score": 680.0},
    {"age": 35.0, "income": 70000.0, "credit_score": 700.0}
  ]
}
```

### 3. Check for Drift Between Versions

```json
POST /validation/drift-check
{
  "feature_set_name": "customer_features",
  "baseline_version": 1,
  "current_version": 3
}
```

> **Note:** The KS drift detection test requires a minimum of 8 records per
> version to reach statistical significance (p-value < 0.05). With fewer
> records the means may differ visibly but drift will not be flagged.

### 4. View HTML Report

```
GET http://localhost:8000/validation/html-report/customer_features/1
```

Open directly in browser to see a formatted validation report.

---

## Run Tests

```bash
pytest tests/ -v
```

---

## Key Features

- **Schema Registry** — enforces feature contracts on every submission
- **Automatic Versioning** — every submission gets an incremented version number
- **Missing Value Detection** — flags None and NaN values per feature
- **Outlier Detection** — Z-score method flags values beyond 3 standard deviations
- **Drift Detection** — Kolmogorov-Smirnov test compares feature distributions across versions (requires 8+ records per version for statistical significance)
- **HTML Reports** — styled validation reports viewable directly in the browser
- **Dockerized** — full stack runs with a single `docker compose up --build`
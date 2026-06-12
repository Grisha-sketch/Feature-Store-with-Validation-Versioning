import os
from fastapi import FastAPI
from app.db.database import engine
from app.db import models
from app.routers import features, validation

# ── Auto-create required folders ─────────────────────────────────────────────
os.makedirs("logs", exist_ok=True)
os.makedirs("reports/output", exist_ok=True)

# ── Create database tables ────────────────────────────────────────────────────
# Creates all tables defined in db/models.py if they don't exist yet
models.Base.metadata.create_all(bind=engine)

# ── Create FastAPI app ────────────────────────────────────────────────────────
app = FastAPI(
    title="Feature Store with Validation & Versioning",
    description=(
        "A production-grade feature store that stores ML features, "
        "validates incoming data, detects outliers, tracks versions, "
        "detects drift, and generates validation reports."
    ),
    version="1.0.0"
)

# ── Register routers ──────────────────────────────────────────────────────────
app.include_router(features.router)    # /features endpoints
app.include_router(validation.router)  # /validation endpoints


# ── Root endpoint ─────────────────────────────────────────────────────────────
@app.get("/")
def root():
    return {
        "message": "Feature Store API is running.",
        "docs": "Visit /docs for the interactive API interface.",
        "endpoints": {
            "features": "/features",
            "validation": "/validation"
        }
    }
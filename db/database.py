import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ── Database URL ─────────────────────────────────────────────────────────────
# Reads credentials from .env file
# Format: postgresql://username:password@host:port/database_name
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql://postgres:password@localhost:5432/featurestore"
)

# ── SQLAlchemy Engine ─────────────────────────────────────────────────────────
# The engine is the core connection to PostgreSQL
engine = create_engine(DATABASE_URL)

# ── Session Factory ───────────────────────────────────────────────────────────
# Each request gets its own session (connection to the database)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# ── Base Class ────────────────────────────────────────────────────────────────
# All database table models will inherit from this
Base = declarative_base()


# ── Dependency ────────────────────────────────────────────────────────────────
def get_db():
    """
    FastAPI dependency that provides a database session per request.
    Automatically closes the session when the request is done.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
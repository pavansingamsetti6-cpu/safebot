from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings
import os

# Prefer DATABASE_URL (e.g., Neon Postgres). Fallback to local SQLite.
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

if DATABASE_URL:
    # Ensure SSL for Neon if not already present
    if "sslmode=" not in DATABASE_URL:
        DATABASE_URL = f"{DATABASE_URL}{'&' if '?' in DATABASE_URL else '?'}sslmode=require"
    engine = create_engine(DATABASE_URL, pool_pre_ping=True)
else:
    # Ensure database directory exists
    os.makedirs(os.path.dirname(settings.DB_PATH), exist_ok=True)
    engine = create_engine(
        settings.SQLALCHEMY_DATABASE_URI, connect_args={"check_same_thread": False}
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()

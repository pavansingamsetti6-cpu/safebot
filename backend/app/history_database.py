from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings
import os

# Prefer DATABASE_URL (e.g., Neon Postgres). Fallback to local SQLite for history.
DATABASE_URL = os.getenv("DATABASE_URL", "").strip()

if DATABASE_URL:
    # Ensure SSL for Neon if not already present
    if "sslmode=" not in DATABASE_URL:
        DATABASE_URL = f"{DATABASE_URL}{'&' if '?' in DATABASE_URL else '?'}sslmode=require"
    history_engine = create_engine(DATABASE_URL, pool_pre_ping=True)
else:
    # Ensure history database directory exists
    HISTORY_DB_PATH = getattr(settings, 'HISTORY_DB_PATH', os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'database', 'history.db')))
    os.makedirs(os.path.dirname(HISTORY_DB_PATH), exist_ok=True)
    history_engine = create_engine(
        f"sqlite:///{HISTORY_DB_PATH}", connect_args={"check_same_thread": False}
    )

HistorySessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=history_engine)

HistoryBase = declarative_base()


def ensure_history_migrations() -> None:
    """Lightweight migrations for SQLite when models change.

    Adds missing columns to messages table: response_id, accuracy
    without dropping data. Safe to run on every startup.
    """
    try:
        # Only applies to SQLite
        if not DATABASE_URL:
            with history_engine.connect() as conn:
                res = conn.exec_driver_sql("PRAGMA table_info(messages);")
                cols = {row[1] for row in res.fetchall()}  # row[1] is the column name
                if 'response_id' not in cols:
                    conn.exec_driver_sql("ALTER TABLE messages ADD COLUMN response_id INTEGER;")
                if 'accuracy' not in cols:
                    conn.exec_driver_sql("ALTER TABLE messages ADD COLUMN accuracy FLOAT;")
    except Exception:
        # Best effort; if this fails, app still boots but history extras may be missing
        pass

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from .config import settings
import os

# Ensure feedback database directory exists
os.makedirs(os.path.dirname(settings.FEEDBACK_DB_PATH), exist_ok=True)

feedback_engine = create_engine(
    settings.FEEDBACK_DATABASE_URI, connect_args={"check_same_thread": False}
)
FeedbackSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=feedback_engine)

FeedbackBase = declarative_base()

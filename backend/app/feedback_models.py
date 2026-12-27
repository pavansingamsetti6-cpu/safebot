from sqlalchemy import Column, Integer, Text, DateTime
from datetime import datetime
from .feedback_database import FeedbackBase

class Guidance(FeedbackBase):
    __tablename__ = "guidance"

    id = Column(Integer, primary_key=True, index=True)
    question = Column(Text, nullable=False)
    feedback = Column(Text, nullable=False)
    vector = Column(Text, nullable=False)  # JSON string list
    created_at = Column(DateTime, default=datetime.utcnow)

from typing import List, Optional
from pydantic import BaseModel


class ChatRequest(BaseModel):
    question: str
    conversation_id: Optional[int] = None


class ChatResponse(BaseModel):
    response_id: int
    question: str
    answer: str
    accuracy: Optional[float] = None
    conversation_id: Optional[int] = None


class RatingRequest(BaseModel):
    response_id: int
    rating: int


class RegenerateRequest(BaseModel):
    response_id: int


class FeedbackRequest(BaseModel):
    response_id: int
    rating: int
    feedback: Optional[str] = None


class AnalyticsResponse(BaseModel):
    ratings_distribution: dict
    common_feedback: List[str]
    accuracy_trend: List[float]


# Conversation/history
class ConversationCreate(BaseModel):
    title: Optional[str] = None


class ConversationItem(BaseModel):
    id: int
    title: str
    created_at: str
    updated_at: str


class MessageItem(BaseModel):
    id: int
    conversation_id: int
    role: str
    content: str
    response_id: Optional[int] = None
    accuracy: Optional[float] = None
    created_at: str


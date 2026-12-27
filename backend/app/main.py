from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .routers import chat, history
from .config import settings
from .database import Base, engine
from . import models  # ensure models are imported so tables are known
from .feedback_database import FeedbackBase, feedback_engine
from . import feedback_models  # ensure feedback models are imported
from .history_database import HistoryBase, history_engine, ensure_history_migrations
from . import history_models  # ensure history models are imported

app = FastAPI(title="Chatbot API", version="0.1.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ALLOW_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(chat.router)
app.include_router(history.router)


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.on_event("startup")
async def on_startup():
    # Create tables if they don't exist
    Base.metadata.create_all(bind=engine)
    FeedbackBase.metadata.create_all(bind=feedback_engine)
    HistoryBase.metadata.create_all(bind=history_engine)
    ensure_history_migrations()

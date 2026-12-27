from typing import Optional, List
import json
import numpy as np
from sentence_transformers import SentenceTransformer
from sqlalchemy.orm import Session
from ..config import settings
from ..feedback_database import FeedbackSessionLocal
from .. import feedback_models

_model = None

def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(settings.EMBEDDING_MODEL)
    return _model


def _embed(texts: List[str]) -> List[List[float]]:
    model = _get_model()
    embs = model.encode(texts, convert_to_numpy=True, normalize_embeddings=True)
    return embs.tolist()


def save_guidance(question: str, feedback: str) -> None:
    try:
        vec = _embed([question])[0]
    except Exception:
        vec = []
    session: Session = FeedbackSessionLocal()
    try:
        g = feedback_models.Guidance(question=question, feedback=feedback, vector=json.dumps(vec))
        session.add(g)
        session.commit()
    finally:
        session.close()


def find_guidance(question: str) -> Optional[str]:
    try:
        qvec = np.array(_embed([question])[0])
    except Exception:
        return None
    session: Session = FeedbackSessionLocal()
    try:
        rows = session.query(feedback_models.Guidance).all()
        best = None
        best_sim = -1.0
        for g in rows:
            try:
                vec = np.array(json.loads(g.vector))
                sim = float(np.dot(qvec, vec))
            except Exception:
                continue
            if sim > best_sim:
                best_sim = sim
                best = g
        if best and best_sim >= settings.GUIDANCE_SIM_THRESHOLD:
            return best.feedback
        return None
    finally:
        session.close()

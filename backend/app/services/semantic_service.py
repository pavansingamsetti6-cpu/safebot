from typing import Optional, List
import numpy as np
from sqlalchemy.orm import Session
import json
from sentence_transformers import SentenceTransformer, util
from ..services import db_service
from ..models import Response, Embedding
from ..config import settings
import re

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


_STOP = {
    "the","a","an","and","or","but","to","of","in","on","for","with","by","is","are","am","be","as","at","it","that","this","these","those","i","you","we","they","he","she","him","her","them","our","your","their","my"
}

def _norm_tokens(t: str) -> List[str]:
    t = t.lower()
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    toks = [w for w in t.split() if w and w not in _STOP]
    return toks

def _token_overlap(a: str, b: str) -> float:
    ta = set(_norm_tokens(a))
    tb = set(_norm_tokens(b))
    if not ta or not tb:
        return 0.0
    inter = len(ta & tb)
    uni = len(ta | tb)
    return inter / uni


async def store_embedding(db: Session, response_id: int, question: str):
    try:
        vec = _embed([question])[0]
        db_service.store_embedding(db, response_id, vec)
    except Exception:
        # If embeddings fail, silently skip; rest of app should still work
        pass


async def find_similar(db: Session, question: str) -> Optional[Response]:
    try:
        target_vec = np.array(_embed([question])[0])
    except Exception:
        return None
    try:
        pairs = db.query(Response, Embedding).join(Embedding, Response.id == Embedding.response_id).all()
    except Exception:
        return None
    best = None
    best_sim = -1.0
    best_resp_question = None
    for resp, emb in pairs:
        try:
            vec = np.array(json.loads(emb.vector))
            sim = float(np.dot(target_vec, vec))
        except Exception:
            continue
        if sim > best_sim:
            best_sim = sim
            best = resp
            best_resp_question = resp.question
    if best and best_sim >= settings.SEMANTIC_SIM_THRESHOLD:
        return best
    if best and best_sim >= max(settings.SEMANTIC_SIM_THRESHOLD - 0.07, 0.5):
        try:
            ov = _token_overlap(question, best_resp_question or "")
            if ov >= 0.6:
                return best
        except Exception:
            pass
    return None

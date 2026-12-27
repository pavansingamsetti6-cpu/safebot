from sqlalchemy.orm import Session
from collections import Counter
from typing import Optional, List, Dict
import json
from .. import models


def create_response(db: Session, question: str, answer: str, accuracy: Optional[float] = None) -> models.Response:
    resp = models.Response(question=question, answer=answer, accuracy=accuracy)
    db.add(resp)
    db.commit()
    db.refresh(resp)
    return resp


def store_embedding(db: Session, response_id: int, vector: List[float]):
    emb = models.Embedding(response_id=response_id, vector=json.dumps(vector))
    db.add(emb)
    db.commit()


def get_response(db: Session, response_id: int) -> Optional[models.Response]:
    return db.query(models.Response).filter(models.Response.id == response_id).first()


def update_answer(db: Session, response_id: int, new_answer: str) -> models.Response:
    resp = get_response(db, response_id)
    resp.answer = new_answer
    db.add(resp)
    db.commit()
    db.refresh(resp)
    return resp


def delete_response(db: Session, response_id: int) -> None:
    emb = db.query(models.Embedding).filter(models.Embedding.response_id == response_id).first()
    if emb:
        db.delete(emb)
        db.commit()
    resp = get_response(db, response_id)
    if resp:
        db.delete(resp)
        db.commit()


def update_rating_and_feedback(db: Session, response_id: int, rating: int, feedback: Optional[str]):
    if rating < 5:
        delete_response(db, response_id)
        return None
    resp = get_response(db, response_id)
    resp.rating = rating
    if rating == 4 and feedback:
        resp.feedback = feedback
    db.add(resp)
    db.commit()
    db.refresh(resp)
    return resp


def get_ratings_distribution(db: Session) -> Dict[str, int]:
    counts = {str(i): 0 for i in range(1, 6)}
    for r in db.query(models.Response).all():
        if r.rating:
            counts[str(r.rating)] += 1
    return counts


def get_common_feedback(db: Session) -> List[str]:
    texts = [r.feedback for r in db.query(models.Response).filter(models.Response.feedback.isnot(None)).all() if r.feedback]
    words = []
    for t in texts:
        words.extend([w.lower() for w in t.split() if len(w) > 3])
    most_common = Counter(words).most_common(5)
    return [w for w, _ in most_common]


def get_accuracy_trend(db: Session) -> List[float]:
    rows = db.query(models.Response).filter(models.Response.accuracy.isnot(None)).order_by(models.Response.created_at.asc()).all()
    return [float(r.accuracy) for r in rows]

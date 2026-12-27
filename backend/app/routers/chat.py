from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from ..database import SessionLocal
from .. import schemas
from ..services import db_service, model_service, semantic_service, safety_service, accuracy_service, guidance_service
from ..services import formatting_service
from ..services import history_service
from ..config import settings

router = APIRouter(prefix="", tags=["chat"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.post("/chat", response_model=schemas.ChatResponse)
async def chat(payload: schemas.ChatRequest, db: Session = Depends(get_db)):
    question = payload.question.strip()
    # Ensure conversation exists in history DB
    conv_id = payload.conversation_id
    if not conv_id:
        try:
            conv = history_service.create_conversation(question[:80] or "New chat")
            conv_id = conv.id
        except Exception:
            conv_id = None
    # Log user message
    if conv_id:
        try:
            history_service.add_message(conv_id, "user", question)
        except Exception:
            pass
    if not safety_service.pre_check(question):
        refusal = "I cannot assist with illegal or harmful activities."
        resp = db_service.create_response(db, question=question, answer=refusal, accuracy=None)
        await semantic_service.store_embedding(db, resp.id, question)
        # Log assistant refusal (no response_id)
        if conv_id:
            try:
                history_service.add_message(conv_id, "assistant", refusal, None, None)
            except Exception:
                pass
        return schemas.ChatResponse(
            response_id=resp.id,
            question=question,
            answer=refusal,
            accuracy=None,
            conversation_id=conv_id,
        )

    # Semantic search for similar past questions (5-star only will remain)
    existing = await semantic_service.find_similar(db, question)
    if existing and existing.rating == 5:
        # Optionally compute accuracy if missing
        acc = existing.accuracy
        if acc is None and settings.ENABLE_ACCURACY_CHECK:
            try:
                acc = await accuracy_service.estimate_accuracy(existing.question, existing.answer)
            except Exception:
                acc = None
        # Log assistant canonical answer
        if conv_id:
            try:
                history_service.add_message(conv_id, "assistant", existing.answer, existing.id, acc)
            except Exception:
                pass
        return schemas.ChatResponse(
            response_id=existing.id,
            question=existing.question,
            answer=existing.answer,
            accuracy=acc,
            conversation_id=conv_id,
        )
    # If not found 5-star, try guidance store (separate feedback DB)
    try:
        guidance = guidance_service.find_guidance(question)
    except Exception:
        guidance = None
    if guidance:
        gen_answer = await model_service.generate_answer(question, guidance=guidance)
        if not safety_service.post_check(gen_answer):
            gen_answer = "I cannot assist with illegal or harmful activities."
        # Apply structured formatting for first-generation answers
        if settings.ENABLE_STRUCTURED_ANSWERS:
            try:
                gen_answer = formatting_service.format_answer(question, gen_answer)
            except Exception:
                pass
        accuracy = None
        if settings.ENABLE_ACCURACY_CHECK:
            try:
                accuracy = await accuracy_service.estimate_accuracy(question, gen_answer)
            except Exception:
                accuracy = None
        resp = db_service.create_response(db, question=question, answer=gen_answer, accuracy=accuracy)
        await semantic_service.store_embedding(db, resp.id, question)
        # Log assistant message
        if conv_id:
            try:
                history_service.add_message(conv_id, "assistant", gen_answer, resp.id, accuracy)
            except Exception:
                pass
        return schemas.ChatResponse(response_id=resp.id, question=question, answer=gen_answer, accuracy=accuracy, conversation_id=conv_id)

    # Call model
    answer = await model_service.generate_answer(question)

    # Post safety
    if not safety_service.post_check(answer):
        answer = "I cannot assist with illegal or harmful activities."
    # Apply structured formatting for first-generation answers
    if settings.ENABLE_STRUCTURED_ANSWERS:
        try:
            answer = formatting_service.format_answer(question, answer)
        except Exception:
            pass

    # Optional accuracy check
    accuracy = None
    if settings.ENABLE_ACCURACY_CHECK:
        try:
            accuracy = await accuracy_service.estimate_accuracy(question, answer)
        except Exception:
            accuracy = None

    # Store in DB with embedding
    resp = db_service.create_response(db, question=question, answer=answer, accuracy=accuracy)
    await semantic_service.store_embedding(db, resp.id, question)
    # Log assistant message
    if conv_id:
        try:
            history_service.add_message(conv_id, "assistant", answer, resp.id, accuracy)
        except Exception:
            pass

    return schemas.ChatResponse(response_id=resp.id, question=question, answer=answer, accuracy=accuracy, conversation_id=conv_id)


@router.post("/regenerate")
async def regenerate(payload: schemas.RegenerateRequest, db: Session = Depends(get_db)):
    resp = db_service.get_response(db, payload.response_id)
    if not resp:
        raise HTTPException(status_code=404, detail="Response not found")

    # Allow regenerate if unrated or rated 1–3; block only if explicitly >3
    if resp.rating is not None and resp.rating > 3:
        raise HTTPException(status_code=400, detail="Regeneration not allowed for >3 star ratings")

    new_answer = await model_service.generate_answer(resp.question)
    if not safety_service.post_check(new_answer):
        new_answer = "I'm unable to provide that information."

    resp = db_service.update_answer(db, resp.id, new_answer)
    return {"response_id": resp.id, "answer": resp.answer}


@router.post("/feedback")
async def feedback(payload: schemas.FeedbackRequest, db: Session = Depends(get_db)):
    resp = db_service.get_response(db, payload.response_id)
    if not resp:
        raise HTTPException(status_code=404, detail="Response not found")

    if payload.rating < 1 or payload.rating > 5:
        raise HTTPException(status_code=400, detail="Rating must be 1-5")

    # Ratings <=3: regenerate inline, delete original, and return regenerated answer (do not store)
    if payload.rating <= 3:
        new_answer = await model_service.generate_answer(resp.question)
        if not safety_service.post_check(new_answer):
            new_answer = "I cannot assist with illegal or harmful activities."
        # Create a fresh response for the regenerated answer so user can rate again
        new_accuracy = None
        if settings.ENABLE_ACCURACY_CHECK:
            try:
                new_accuracy = await accuracy_service.estimate_accuracy(resp.question, new_answer)
            except Exception:
                new_accuracy = None
        new_resp = db_service.create_response(db, question=resp.question, answer=new_answer, accuracy=new_accuracy)
        await semantic_service.store_embedding(db, new_resp.id, resp.question)
        # Delete the original to enforce only 5-star permanence
        db_service.delete_response(db, resp.id)
        return {
            "ok": True,
            "response_id": payload.response_id,
            "deleted": True,
            "regenerated_answer": new_answer,
            "regenerated_response_id": new_resp.id,
            "regenerated_accuracy": new_accuracy,
        }

    # Rating 4: save feedback to guidance DB, then delete original
    if payload.rating == 4:
        if (payload.feedback or "").strip():
            try:
                guidance_service.save_guidance(resp.question, payload.feedback.strip())
            except Exception:
                pass
        db_service.delete_response(db, resp.id)
        return {"ok": True, "response_id": payload.response_id, "deleted": True}

    # Rating 5: keep as canonical
    updated = db_service.update_rating_and_feedback(db, resp.id, payload.rating, payload.feedback)
    return {"ok": True, "response_id": updated.id, "deleted": False}


@router.get("/analytics", response_model=schemas.AnalyticsResponse)
async def analytics(db: Session = Depends(get_db)):
    ratings_distribution = db_service.get_ratings_distribution(db)
    common_feedback = db_service.get_common_feedback(db)
    accuracy_trend = db_service.get_accuracy_trend(db)
    return schemas.AnalyticsResponse(
        ratings_distribution=ratings_distribution,
        common_feedback=common_feedback,
        accuracy_trend=accuracy_trend,
    )

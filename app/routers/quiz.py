from fastapi import APIRouter, Depends, Query

from app.dependencies import get_current_user, get_db
from app.schemas.quiz import AnswerRequest, GenerateQuizRequest
from app.services.quiz import (
    answer_question,
    complete_quiz,
    generate_weekly_quiz,
    get_pending_quiz,
    get_quiz_history,
)
from supabase import Client

router = APIRouter(prefix="/quiz", tags=["quiz"])


@router.post("/generate")
def generate(
    body: GenerateQuizRequest,
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    result = generate_weekly_quiz(db, user.id, num_questions=body.num_questions)
    return result


@router.post("/answer")
def answer(
    body: AnswerRequest,
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    return answer_question(db, body.question_id, body.user_answer, body.correct_answer)


@router.post("/{quiz_id}/complete")
def complete(
    quiz_id: str,
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    return complete_quiz(db, quiz_id, user.id)


@router.get("/history")
def history(
    limit: int = Query(10, ge=1, le=50),
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    return {"data": get_quiz_history(db, user.id, limit=limit)}


@router.get("/pending")
def pending(
    db: Client = Depends(get_db),
    user: dict = Depends(get_current_user),
):
    quiz = get_pending_quiz(db, user.id)
    if not quiz:
        return {"data": None, "message": "No pending quiz"}
    return {"data": quiz}

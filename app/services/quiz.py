import random
from datetime import UTC, datetime, timedelta

from app.services.progress import get_studied_since
from supabase import Client


def _current_week_start() -> datetime:
    now = datetime.now(UTC)
    monday = now - timedelta(days=now.weekday())
    return monday.replace(hour=0, minute=0, second=0, microsecond=0)


def generate_weekly_quiz(
    client: Client,
    user_id: str,
    num_questions: int = 10,
) -> dict:
    week_start = _current_week_start()
    studied = get_studied_since(client, user_id, week_start)
    if not studied:
        return {"error": "No vocab studied this week. Study some vocab first!"}

    quiz_items = random.sample(studied, min(num_questions, len(studied)))

    quiz_res = (
        client.table("quizzes")
        .insert(
            {
                "user_id": user_id,
                "week_start": week_start.date().isoformat(),
                "total_questions": len(quiz_items),
            }
        )
        .execute()
    )
    quiz = quiz_res.data[0]

    questions = []
    for item in quiz_items:
        q_res = (
            client.table("quiz_questions")
            .insert({"quiz_id": quiz["id"], "vocab_id": item["vocab_id"]})
            .execute()
        )
        q = q_res.data[0]
        q["vocab"] = item.get("vocab", {})
        questions.append(q)

    quiz["questions"] = questions
    return quiz


def answer_question(
    client: Client, question_id: str, user_answer: str, correct_answer: str
) -> dict:
    is_correct = user_answer.strip().lower() == correct_answer.strip().lower()
    res = (
        client.table("quiz_questions")
        .update({"user_answer": user_answer, "is_correct": is_correct})
        .eq("id", question_id)
        .execute()
    )
    return {"is_correct": is_correct, "data": res.data}


def complete_quiz(client: Client, quiz_id: str) -> dict:
    questions = (client.table("quiz_questions").select("*").eq("quiz_id", quiz_id).execute()).data

    correct = sum(1 for q in questions if q.get("is_correct"))

    quiz_res = (
        client.table("quizzes")
        .update(
            {
                "score": correct,
                "completed_at": datetime.now(UTC).isoformat(),
            }
        )
        .eq("id", quiz_id)
        .execute()
    )

    quiz = quiz_res.data[0]
    for q in questions:
        score_val = 1 if q.get("is_correct") else 0
        client.table("user_vocab_progress").update({"last_quiz_score": score_val}).eq(
            "user_id", quiz["user_id"]
        ).eq("vocab_id", q["vocab_id"]).execute()

    return {
        "quiz_id": quiz_id,
        "score": correct,
        "total": len(questions),
        "percentage": round(correct / len(questions) * 100) if questions else 0,
    }


def get_quiz_history(client: Client, user_id: str, limit: int = 10) -> list[dict]:
    return (
        client.table("quizzes")
        .select("*")
        .eq("user_id", user_id)
        .not_.is_("completed_at", "null")
        .order("created_at", desc=True)
        .limit(limit)
        .execute()
    ).data


def get_pending_quiz(client: Client, user_id: str) -> dict | None:
    res = (
        client.table("quizzes")
        .select("*, quiz_questions(*, vocab(*))")
        .eq("user_id", user_id)
        .is_("completed_at", "null")
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    return res.data[0] if res.data else None

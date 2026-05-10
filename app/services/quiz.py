import random
from datetime import UTC, datetime, timedelta

from app.services.progress import get_studied_kanji_since, get_studied_since
from supabase import Client


def _current_week_start() -> datetime:
    now = datetime.now(UTC)
    monday = now - timedelta(days=now.weekday())
    return monday.replace(hour=0, minute=0, second=0, microsecond=0)


def _generate_choices(correct_meaning: str, all_meanings: list[str]) -> list[str]:
    wrong = [m for m in all_meanings if m.lower() != correct_meaning.lower()]
    distractors = random.sample(wrong, min(3, len(wrong)))
    choices = distractors + [correct_meaning]
    random.shuffle(choices)
    return choices


def _collect_meanings(client: Client, studied_vocab: list[dict], studied_kanji: list[dict]) -> list[str]:
    meanings = set()
    for item in studied_vocab:
        eng = item.get("vocab", {}).get("english", "")
        if eng:
            meanings.add(eng)
    for item in studied_kanji:
        m = item.get("kanji", {}).get("meaning", "")
        if m:
            meanings.add(m)
    if len(meanings) < 4:
        extra_vocab = client.table("vocab").select("english").limit(30).execute().data
        for row in extra_vocab:
            if row.get("english"):
                meanings.add(row["english"])
        extra_kanji = client.table("kanji").select("meaning").limit(30).execute().data
        for row in extra_kanji:
            if row.get("meaning"):
                meanings.add(row["meaning"])
    return list(meanings)


def generate_weekly_quiz(
    client: Client,
    user_id: str,
    num_questions: int = 10,
) -> dict:
    week_start = _current_week_start()
    studied_vocab = get_studied_since(client, user_id, week_start)
    studied_kanji = get_studied_kanji_since(client, user_id, week_start)

    if not studied_vocab and not studied_kanji:
        return {"error": "Nothing studied this week. Study some vocab or kanji first!"}

    pool: list[dict] = []
    for item in studied_vocab:
        vocab = item.get("vocab", {})
        pool.append({
            "type": "vocab",
            "item_id": item["vocab_id"],
            "display": vocab.get("japanese", ""),
            "correct_answer": vocab.get("english", ""),
            "item_data": vocab,
        })
    for item in studied_kanji:
        kanji = item.get("kanji", {})
        pool.append({
            "type": "kanji",
            "item_id": item["kanji_id"],
            "display": kanji.get("kanji", ""),
            "correct_answer": kanji.get("meaning", ""),
            "item_data": kanji,
        })

    quiz_items = random.sample(pool, min(num_questions, len(pool)))
    all_meanings = _collect_meanings(client, studied_vocab, studied_kanji)

    quiz_res = (
        client.table("quizzes")
        .insert({
            "user_id": user_id,
            "week_start": week_start.date().isoformat(),
            "total_questions": len(quiz_items),
        })
        .execute()
    )
    quiz = quiz_res.data[0]

    questions = []
    for item in quiz_items:
        insert_data: dict = {"quiz_id": quiz["id"], "question_type": item["type"]}
        if item["type"] == "vocab":
            insert_data["vocab_id"] = item["item_id"]
        else:
            insert_data["kanji_id"] = item["item_id"]

        q_res = client.table("quiz_questions").insert(insert_data).execute()
        q = q_res.data[0]
        q["question_type"] = item["type"]
        q["display"] = item["display"]
        q["correct_answer"] = item["correct_answer"]
        q["choices"] = _generate_choices(item["correct_answer"], all_meanings)
        if item["type"] == "vocab":
            q["vocab"] = item["item_data"]
        else:
            q["kanji"] = item["item_data"]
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


def complete_quiz(client: Client, quiz_id: str, user_id: str) -> dict:
    questions = (client.table("quiz_questions").select("*").eq("quiz_id", quiz_id).execute()).data

    correct = sum(1 for q in questions if q.get("is_correct"))
    total = len(questions)

    quiz_res = (
        client.table("quizzes")
        .update({
            "score": correct,
            "completed_at": datetime.now(UTC).isoformat(),
        })
        .eq("id", quiz_id)
        .eq("user_id", user_id)
        .execute()
    )

    if not quiz_res.data:
        return {"quiz_id": quiz_id, "score": 0, "total": 0, "percentage": 0}

    quiz = quiz_res.data[0]
    for q in questions:
        score_val = 1 if q.get("is_correct") else 0
        if q.get("vocab_id"):
            client.table("user_vocab_progress").update({"last_quiz_score": score_val}).eq(
                "user_id", quiz["user_id"]
            ).eq("vocab_id", q["vocab_id"]).execute()
        elif q.get("kanji_id"):
            client.table("user_kanji_progress").update({"last_quiz_score": score_val}).eq(
                "user_id", quiz["user_id"]
            ).eq("kanji_id", q["kanji_id"]).execute()

    return {
        "quiz_id": quiz_id,
        "score": correct,
        "total": total,
        "percentage": round(correct / total * 100) if total > 0 else 0,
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
        .select("*, quiz_questions(*, vocab(*), kanji(*))")
        .eq("user_id", user_id)
        .is_("completed_at", "null")
        .order("created_at", desc=True)
        .limit(1)
        .execute()
    )
    if not res.data:
        return None

    quiz = res.data[0]

    all_meanings: set[str] = set()
    extra_vocab = client.table("vocab").select("english").limit(30).execute().data
    for row in extra_vocab:
        if row.get("english"):
            all_meanings.add(row["english"])
    extra_kanji = client.table("kanji").select("meaning").limit(30).execute().data
    for row in extra_kanji:
        if row.get("meaning"):
            all_meanings.add(row["meaning"])

    questions = quiz.pop("quiz_questions", [])
    for q in questions:
        q_type = q.get("question_type", "vocab")
        if q_type == "kanji":
            kanji = q.get("kanji") or {}
            correct = kanji.get("meaning", "")
            q["display"] = kanji.get("kanji", "")
            q["correct_answer"] = correct
        else:
            vocab = q.get("vocab") or {}
            correct = vocab.get("english", "")
            q["display"] = vocab.get("japanese", "")
            q["correct_answer"] = correct
        if correct:
            all_meanings.add(correct)

    meanings_list = list(all_meanings)
    for q in questions:
        correct = q.get("correct_answer", "")
        q["choices"] = _generate_choices(correct, meanings_list) if correct else []

    quiz["questions"] = questions
    return quiz

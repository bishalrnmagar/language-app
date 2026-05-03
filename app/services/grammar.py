from datetime import UTC, datetime

from supabase import Client


def mark_grammar_read(client: Client, user_id: str, grammar_id: int) -> list[dict]:
    res = (
        client.table("user_grammar_progress")
        .upsert(
            {
                "user_id": user_id,
                "grammar_id": grammar_id,
                "read_at": datetime.now(UTC).isoformat(),
            },
            on_conflict="user_id,grammar_id",
        )
        .execute()
    )
    client.rpc(
        "increment_grammar_review_count",
        {"p_user_id": user_id, "p_grammar_id": grammar_id},
    ).execute()
    return res.data


def get_studied_grammar(
    client: Client, user_id: str, level: str | None = None
) -> list[dict]:
    query = (
        client.table("user_grammar_progress")
        .select("*, grammar(*)")
        .eq("user_id", user_id)
        .order("read_at", desc=True)
    )
    if level:
        query = query.eq("grammar.level", level)
    return query.execute().data


def get_grammar_stats(client: Client, user_id: str) -> dict:
    total = (
        client.table("user_grammar_progress")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .execute()
    )
    by_level = (
        client.table("user_grammar_progress")
        .select("grammar(level)")
        .eq("user_id", user_id)
        .execute()
    )
    level_counts: dict[str, int] = {}
    for row in by_level.data:
        lvl = row.get("grammar", {}).get("level", "?")
        level_counts[lvl] = level_counts.get(lvl, 0) + 1

    return {
        "total_studied": total.count,
        "by_level": level_counts,
    }

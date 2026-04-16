from datetime import UTC, datetime

from supabase import Client


def mark_as_read(client: Client, user_id: str, vocab_id: int) -> list[dict]:
    """
    Mark a vocab item as read/studied.
    If already read, updates read_at and increments times_reviewed.
    """
    res = (
        client.table("user_vocab_progress")
        .upsert(
            {
                "user_id": user_id,
                "vocab_id": vocab_id,
                "read_at": datetime.now(UTC).isoformat(),
            },
            on_conflict="user_id,vocab_id",
        )
        .execute()
    )
    client.rpc(
        "increment_review_count",
        {"p_user_id": user_id, "p_vocab_id": vocab_id},
    ).execute()
    return res.data


def get_studied_vocab(client: Client, user_id: str, level: str | None = None) -> list[dict]:
    query = (
        client.table("user_vocab_progress")
        .select("*, vocab(*)")
        .eq("user_id", user_id)
        .order("read_at", desc=True)
    )
    if level:
        query = query.eq("vocab.level", level)
    return query.execute().data


def get_studied_since(client: Client, user_id: str, since: datetime) -> list[dict]:
    return (
        client.table("user_vocab_progress")
        .select("*, vocab(*)")
        .eq("user_id", user_id)
        .gte("read_at", since.isoformat())
        .order("read_at", desc=True)
        .execute()
    ).data


def get_progress_stats(client: Client, user_id: str) -> dict:
    total = (
        client.table("user_vocab_progress")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .execute()
    )
    by_level = (
        client.table("user_vocab_progress").select("vocab(level)").eq("user_id", user_id).execute()
    )
    level_counts: dict[str, int] = {}
    for row in by_level.data:
        lvl = row.get("vocab", {}).get("level", "?")
        level_counts[lvl] = level_counts.get(lvl, 0) + 1

    return {
        "total_studied": total.count,
        "by_level": level_counts,
    }

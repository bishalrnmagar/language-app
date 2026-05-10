from datetime import UTC, datetime

from supabase import Client


def mark_as_read(client: Client, user_id: str, vocab_id: int) -> list[dict]:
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


def get_studied_kanji_since(client: Client, user_id: str, since: datetime) -> list[dict]:
    return (
        client.table("user_kanji_progress")
        .select("*, kanji(*)")
        .eq("user_id", user_id)
        .gte("read_at", since.isoformat())
        .order("read_at", desc=True)
        .execute()
    ).data


def mark_kanji_as_read(client: Client, user_id: str, kanji_id: int) -> list[dict]:
    res = (
        client.table("user_kanji_progress")
        .upsert(
            {
                "user_id": user_id,
                "kanji_id": kanji_id,
                "read_at": datetime.now(UTC).isoformat(),
            },
            on_conflict="user_id,kanji_id",
        )
        .execute()
    )
    return res.data


def get_studied_kanji(client: Client, user_id: str, level: str | None = None) -> list[dict]:
    query = (
        client.table("user_kanji_progress")
        .select("*, kanji(*)")
        .eq("user_id", user_id)
        .order("read_at", desc=True)
    )
    if level:
        query = query.eq("kanji.level", level)
    return query.execute().data


def get_progress_stats(client: Client, user_id: str) -> dict:
    vocab_total = (
        client.table("user_vocab_progress")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .execute()
    )
    vocab_by_level = (
        client.table("user_vocab_progress").select("vocab(level)").eq("user_id", user_id).execute()
    )
    vocab_levels: dict[str, int] = {}
    for row in vocab_by_level.data:
        vocab = row.get("vocab") or {}
        lvl = vocab.get("level") or "?"
        vocab_levels[lvl] = vocab_levels.get(lvl, 0) + 1

    kanji_total = (
        client.table("user_kanji_progress")
        .select("id", count="exact")
        .eq("user_id", user_id)
        .execute()
    )
    kanji_by_level = (
        client.table("user_kanji_progress").select("kanji(level)").eq("user_id", user_id).execute()
    )
    kanji_levels: dict[str, int] = {}
    for row in kanji_by_level.data:
        kanji = row.get("kanji") or {}
        lvl = kanji.get("level") or "?"
        kanji_levels[lvl] = kanji_levels.get(lvl, 0) + 1

    return {
        "total_studied": vocab_total.count,
        "by_level": vocab_levels,
        "kanji_studied": kanji_total.count,
        "kanji_by_level": kanji_levels,
    }

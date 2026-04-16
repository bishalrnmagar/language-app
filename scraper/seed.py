"""
Seed script — reads the scraped JSON and populates both the `kanji` and
`vocab` tables in Supabase.

Usage:
    python -m scraper.seed                          # seed both tables
    python -m scraper.seed --only kanji             # seed kanji only
    python -m scraper.seed --only vocab             # seed vocab only
    python -m scraper.seed --dry-run                # preview without inserting
    python -m scraper.seed --json path/to/file.json # use a custom JSON file
"""

import argparse
import json
import os
import sys
from pathlib import Path

# Fix Windows console encoding for Japanese characters
if sys.stdout.encoding != "utf-8":
    sys.stdout.reconfigure(encoding="utf-8")

from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_JSON = PROJECT_ROOT / "scraped_data" / "complete_jlpt_grammar_list.json"


# ---------------------------------------------------------------------------
# Normalizers
# ---------------------------------------------------------------------------


def normalize_kanji(raw: dict) -> dict:
    """Normalize a raw kanji row into the DB schema."""
    return {
        "number": int(raw["#"]) if raw.get("#", "").isdigit() else None,
        "kanji": raw.get("Kanji", "").strip(),
        "onyomi": raw.get("Onyomi", "").strip() or None,
        "kunyomi": raw.get("Kunyomi", "").strip() or None,
        "meaning": raw.get("Kanji Meaning", "").strip(),
        "level": raw.get("JLPT", "").strip().upper() or None,
    }


def normalize_vocab(raw: dict) -> dict:
    """Normalize a raw vocab/grammar row into the DB schema."""
    return {
        "number": int(raw["#"]) if raw.get("#", "").isdigit() else None,
        "english": raw.get("English", "").strip(),
        "japanese": raw.get("Japanese", "").strip(),
        "meaning": raw.get("Grammar Meaning", "").strip() or None,
        "level": raw.get("Level", "").strip().upper() or None,
    }


# ---------------------------------------------------------------------------
# Split raw data into kanji and vocab lists
# ---------------------------------------------------------------------------


def split_data(data: list[dict]) -> tuple[list[dict], list[dict]]:
    """Split mixed JSON data into (kanji_rows, vocab_rows) based on keys."""
    kanji_rows = []
    vocab_rows = []
    for item in data:
        if "Kanji" in item:
            kanji_rows.append(normalize_kanji(item))
        elif "English" in item:
            vocab_rows.append(normalize_vocab(item))
        else:
            print(f"  Warning: skipping unrecognized row: {list(item.keys())}")
    return kanji_rows, vocab_rows


# ---------------------------------------------------------------------------
# Supabase upsert
# ---------------------------------------------------------------------------


def seed_table(client, table_name: str, rows: list[dict], dedup_key: str):
    """Insert rows into a Supabase table, skipping duplicates."""
    # Fetch existing values for dedup
    print(f"  Checking existing rows in '{table_name}'...")
    existing = set()
    page_size = 1000
    start = 0
    while True:
        res = (
            client.table(table_name).select(dedup_key).range(start, start + page_size - 1).execute()
        )
        for row in res.data:
            existing.add(row.get(dedup_key, ""))
        if len(res.data) < page_size:
            break
        start += page_size

    new_rows = [r for r in rows if r.get(dedup_key, "") not in existing]
    skipped = len(rows) - len(new_rows)
    if skipped:
        print(f"  Skipped {skipped} duplicate rows")

    if not new_rows:
        print(f"  No new rows to insert into '{table_name}'")
        return 0

    batch_size = 500
    inserted = 0
    for i in range(0, len(new_rows), batch_size):
        batch = new_rows[i : i + batch_size]
        client.table(table_name).insert(batch).execute()
        inserted += len(batch)
        print(f"  Inserted {inserted}/{len(new_rows)} rows into '{table_name}'")

    return inserted


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def main():
    parser = argparse.ArgumentParser(description="Seed kanji and vocab tables")
    parser.add_argument(
        "--json",
        default=str(DEFAULT_JSON),
        help="Path to the scraped JSON file",
    )
    parser.add_argument(
        "--only",
        choices=["kanji", "vocab"],
        default=None,
        help="Seed only one table",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Preview the data without inserting",
    )
    args = parser.parse_args()

    # Load JSON
    json_path = Path(args.json)
    if not json_path.exists():
        print(f"Error: file not found: {json_path}")
        sys.exit(1)

    with open(json_path, encoding="utf-8") as f:
        raw_data = json.load(f)

    print(f"Loaded {len(raw_data)} total rows from {json_path.name}")

    kanji_rows, vocab_rows = split_data(raw_data)
    print(f"  Kanji: {len(kanji_rows)} rows")
    print(f"  Vocab: {len(vocab_rows)} rows")

    if args.dry_run:
        print("\n--- DRY RUN (no data will be inserted) ---")
        if args.only != "vocab" and kanji_rows:
            print(f"\nSample kanji row: {json.dumps(kanji_rows[0], ensure_ascii=False)}")
        if args.only != "kanji" and vocab_rows:
            print(f"\nSample vocab row: {json.dumps(vocab_rows[0], ensure_ascii=False)}")
        return

    # Connect to Supabase
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        print("Error: SUPABASE_URL and SUPABASE_KEY must be set in .env")
        sys.exit(1)

    from supabase import create_client

    client = create_client(url, key)

    # Seed tables
    if args.only != "vocab" and kanji_rows:
        print(f"\nSeeding 'kanji' table ({len(kanji_rows)} rows)...")
        seed_table(client, "kanji", kanji_rows, dedup_key="kanji")

    if args.only != "kanji" and vocab_rows:
        print(f"\nSeeding 'vocab' table ({len(vocab_rows)} rows)...")
        seed_table(client, "vocab", vocab_rows, dedup_key="english")

    print("\nDone!")


if __name__ == "__main__":
    main()

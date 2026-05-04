"""
Batch scrape all JLPT levels for vocab, kanji, and grammar from jlptsensei.com.

Usage:
    python -m scraper.scrape_all                    # scrape + seed to Supabase
    python -m scraper.scrape_all --output json      # scrape to JSON only
    python -m scraper.scrape_all --only vocab       # scrape vocab only
    python -m scraper.scrape_all --only kanji       # scrape kanji only
    python -m scraper.scrape_all --only grammar     # scrape grammar only
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

from scraper.scraper import (
    fetch_page,
    extract_tables,
    table_to_dicts,
    detect_next_page,
    normalize_kanji_row,
    write_to_json,
)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRAPED_DATA_DIR = PROJECT_ROOT / "scraped_data"

LEVELS = ["n5", "n4", "n3", "n2", "n1"]

URLS = {
    "vocab": "https://jlptsensei.com/jlpt-{level}-vocabulary-list/",
    "kanji": "https://jlptsensei.com/jlpt-{level}-kanji-list/",
    "grammar": "https://jlptsensei.com/jlpt-{level}-grammar-list/",
}


def scrape_paginated(url: str, max_pages: int = 50, delay: float = 2.0) -> list[dict]:
    import requests
    session = requests.Session()
    all_rows: list[dict] = []
    current_url = url
    page_num = 0

    while current_url and page_num < max_pages:
        page_num += 1
        print(f"  Page {page_num}: {current_url}")

        soup = fetch_page(current_url, session)
        tables = extract_tables(soup)

        if not tables:
            print(f"    No tables found, stopping.")
            break

        rows = table_to_dicts(tables[0])
        print(f"    {len(rows)} rows")
        all_rows.extend(rows)

        next_url = detect_next_page(soup, current_url)
        if next_url == current_url:
            break
        current_url = next_url

        if current_url:
            time.sleep(delay)

    return all_rows


def normalize_vocab(raw: dict, level: str) -> dict:
    # N5/N4 use ごい, N3+ use 語彙 for Japanese column
    japanese = raw.get("ごい", raw.get("語彙", "")).strip()
    vocabulary = raw.get("Vocabulary", "").strip()
    meaning = raw.get("Meaning", "").strip()
    return {
        "number": int(raw["#"]) if raw.get("#", "").isdigit() else None,
        "english": vocabulary,
        "japanese": japanese,
        "meaning": meaning or None,
        "level": level.upper(),
    }


def normalize_kanji(raw: dict, level: str) -> dict:
    # Headers: #, Kanji, Onyomi, Kunyomi, Kanji Meaning
    return {
        "number": int(raw["#"]) if raw.get("#", "").isdigit() else None,
        "kanji": raw.get("Kanji", "").strip(),
        "onyomi": raw.get("Onyomi", "").strip() or None,
        "kunyomi": raw.get("Kunyomi", "").strip() or None,
        "meaning": raw.get("Kanji Meaning", "").strip(),
        "level": level.upper(),
    }


def normalize_grammar(raw: dict, level: str) -> dict:
    # Headers: #, Grammar Lesson, 文法レッスン (japanese), Grammar Meaning
    grammar_point = raw.get("Grammar Lesson", "").strip()
    japanese = raw.get("文法レッスン", raw.get("文法レッスン", "")).strip()
    meaning = raw.get("Grammar Meaning", "").strip()
    return {
        "number": int(raw["#"]) if raw.get("#", "").isdigit() else None,
        "grammar_point": grammar_point,
        "structure": japanese or None,
        "meaning": meaning,
        "example_ja": None,
        "example_en": None,
        "level": level.upper(),
    }


def seed_to_supabase(rows: list[dict], table_name: str, dedup_key: str):
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        print("  SUPABASE_URL/SUPABASE_KEY not set, skipping Supabase insert.")
        return 0

    from supabase import create_client
    client = create_client(url, key)

    existing = set()
    page_size = 1000
    start = 0
    while True:
        res = client.table(table_name).select(dedup_key).range(start, start + page_size - 1).execute()
        for row in res.data:
            existing.add(row.get(dedup_key, ""))
        if len(res.data) < page_size:
            break
        start += page_size

    new_rows = [r for r in rows if r.get(dedup_key, "") not in existing]
    skipped = len(rows) - len(new_rows)
    if skipped:
        print(f"  Skipped {skipped} duplicates")

    if not new_rows:
        print(f"  No new rows for '{table_name}'")
        return 0

    batch_size = 500
    inserted = 0
    for i in range(0, len(new_rows), batch_size):
        batch = new_rows[i : i + batch_size]
        client.table(table_name).insert(batch).execute()
        inserted += len(batch)
        print(f"  Inserted {inserted}/{len(new_rows)} into '{table_name}'")

    return inserted


def main():
    parser = argparse.ArgumentParser(description="Batch scrape all JLPT levels")
    parser.add_argument("--output", choices=["supabase", "json"], default="supabase")
    parser.add_argument("--only", choices=["vocab", "kanji", "grammar"], default=None)
    parser.add_argument("--delay", type=float, default=2.0)
    parser.add_argument("--max-pages", type=int, default=50)
    args = parser.parse_args()

    if sys.stdout.encoding != "utf-8":
        sys.stdout.reconfigure(encoding="utf-8")

    types_to_scrape = [args.only] if args.only else ["vocab", "kanji", "grammar"]

    for data_type in types_to_scrape:
        all_rows: list[dict] = []
        print(f"\n{'='*60}")
        print(f"Scraping {data_type.upper()} for all levels")
        print(f"{'='*60}")

        for level in LEVELS:
            url = URLS[data_type].format(level=level)
            print(f"\n[{level.upper()}] {url}")

            raw = scrape_paginated(url, max_pages=args.max_pages, delay=args.delay)
            if not raw:
                print(f"  No data found for {level.upper()} {data_type}")
                continue

            if data_type == "vocab":
                normalized = [normalize_vocab(r, level) for r in raw]
                normalized = [r for r in normalized if r["japanese"]]
            elif data_type == "kanji":
                normalized = [normalize_kanji(r, level) for r in raw]
                normalized = [r for r in normalized if r["kanji"] and r["meaning"]]
            else:
                normalized = [normalize_grammar(r, level) for r in raw]
                normalized = [r for r in normalized if r["grammar_point"]]

            print(f"  {len(normalized)} normalized rows for {level.upper()}")
            all_rows.extend(normalized)

        print(f"\n--- Total {data_type}: {len(all_rows)} rows ---")

        if not all_rows:
            continue

        if args.output == "json":
            SCRAPED_DATA_DIR.mkdir(exist_ok=True)
            path = SCRAPED_DATA_DIR / f"{data_type}_all_levels.json"
            with open(path, "w", encoding="utf-8") as f:
                json.dump(all_rows, f, ensure_ascii=False, indent=2)
            print(f"  Saved to {path}")
        else:
            dedup_keys = {"vocab": "english", "kanji": "kanji", "grammar": "grammar_point"}
            seed_to_supabase(all_rows, data_type, dedup_keys[data_type])

    print("\nDone!")


if __name__ == "__main__":
    main()

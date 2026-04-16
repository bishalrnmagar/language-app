"""
Dynamic table scraper — works on any site with HTML tables.
Handles pagination automatically and writes to Supabase or JSON fallback.

Usage:
    python -m scraper.scraper                      # uses default config
    python -m scraper.scraper --url <url>           # scrape a specific URL
    python -m scraper.scraper --output json         # force JSON output
    python -m scraper.scraper --max-pages 3         # limit pages to scrape
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv

load_dotenv()

PROJECT_ROOT = Path(__file__).resolve().parent.parent
SCRAPED_DATA_DIR = PROJECT_ROOT / "scraped_data"

# ---------------------------------------------------------------------------
# Table detection & extraction
# ---------------------------------------------------------------------------

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.5",
    "Accept-Encoding": "gzip, deflate",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1",
}


def fetch_page(
    url: str, session: requests.Session | None = None, retries: int = 3
) -> BeautifulSoup:
    """Fetch a page with retry logic for anti-bot challenge pages."""
    s = session or requests.Session()
    for attempt in range(retries):
        resp = s.get(url, headers=DEFAULT_HEADERS, timeout=30)
        # Some sites return 202 with a tiny challenge page — retry with backoff
        if resp.status_code == 202 or len(resp.text) < 10000:
            soup = BeautifulSoup(resp.text, "lxml")
            if not soup.find("table"):
                wait = 3 * (attempt + 1)
                print(f"  Challenge page (attempt {attempt + 1}/{retries}), waiting {wait}s...")
                time.sleep(wait)
                continue
        resp.raise_for_status()
        return BeautifulSoup(resp.text, "lxml")
    # Final attempt — return whatever we got
    return BeautifulSoup(resp.text, "lxml")


def extract_tables(soup: BeautifulSoup) -> list[dict]:
    """Find all <table> elements, return list of {headers, rows}."""
    tables = []
    for table_el in soup.find_all("table"):
        headers = []
        header_row = table_el.find("thead")
        if header_row:
            headers = [th.get_text(strip=True) for th in header_row.find_all(["th", "td"])]
        else:
            first_row = table_el.find("tr")
            if first_row and first_row.find("th"):
                headers = [th.get_text(strip=True) for th in first_row.find_all("th")]

        rows = []
        body = table_el.find("tbody") or table_el
        for tr in body.find_all("tr"):
            cells = tr.find_all(["td", "th"])
            if not cells:
                continue
            row_data = [cell.get_text(strip=True) for cell in cells]
            # skip header-only rows and empty rows
            if row_data == headers:
                continue
            if all(not cell for cell in row_data):
                continue
            rows.append(row_data)

        if rows:
            tables.append({"headers": headers, "rows": rows})
    return tables


def table_to_dicts(table: dict) -> list[dict]:
    """Convert a {headers, rows} table into a list of dicts."""
    headers = table["headers"]
    if not headers:
        headers = [f"col_{i}" for i in range(len(table["rows"][0]))]
    result = []
    for row in table["rows"]:
        # pad or trim row to match header count
        padded = row + [""] * (len(headers) - len(row))
        result.append(dict(zip(headers, padded[: len(headers)], strict=False)))
    return result


# ---------------------------------------------------------------------------
# Pagination detection
# ---------------------------------------------------------------------------


def detect_next_page(soup: BeautifulSoup, current_url: str) -> str | None:
    """Try multiple strategies to find the 'next page' link."""

    # Strategy 1: <a> with rel="next"
    link = soup.find("a", rel="next")
    if link and link.get("href"):
        return urljoin(current_url, link["href"])

    # Strategy 2: <a> with class containing "next" inside a pagination container
    for container in soup.find_all(["nav", "div", "ul"], class_=re.compile(r"pag", re.I)):
        link = container.find("a", class_=re.compile(r"next", re.I))
        if link and link.get("href"):
            return urljoin(current_url, link["href"])
    # Fallback: any <a> with "next" class that also has "page" in its class list
    link = soup.find("a", class_=re.compile(r"next.*page|page.*next", re.I))
    if link and link.get("href"):
        return urljoin(current_url, link["href"])

    # Strategy 3: <a> with text like "Next", ">", ">>", ">"
    for pattern in [r"^next$", r"^>$", r"^>>$", r"^›$", r"^»$"]:
        link = soup.find("a", string=re.compile(pattern, re.I))
        if link and link.get("href"):
            return urljoin(current_url, link["href"])

    # Strategy 4: look for a pagination container and find the active/current
    # page, then get the link after it
    for nav in soup.find_all(["nav", "div", "ul"], class_=re.compile(r"pag", re.I)):
        current = nav.find(["span", "a", "li"], class_=re.compile(r"current|active", re.I))
        if current:
            next_sib = current.find_next_sibling("a") or current.find_next("a")
            if next_sib and next_sib.get("href"):
                return urljoin(current_url, next_sib["href"])

    return None


# ---------------------------------------------------------------------------
# Filename from URL
# ---------------------------------------------------------------------------


def filename_from_url(url: str) -> str:
    """Derive a safe JSON filename from a URL's path."""
    parsed = urlparse(url)
    # Take the path, strip slashes, replace separators with underscores
    slug = parsed.path.strip("/").replace("/", "_").replace("-", "_")
    # Remove non-alphanumeric chars (except underscores)
    slug = re.sub(r"[^a-zA-Z0-9_]", "", slug)
    # Collapse multiple underscores and trim
    slug = re.sub(r"_+", "_", slug).strip("_")
    if not slug:
        slug = parsed.netloc.replace(".", "_")
    return f"{slug}.json"


# ---------------------------------------------------------------------------
# Writers
# ---------------------------------------------------------------------------


def write_to_supabase(data: list[dict], table_name: str, dedup_key: str = "english"):
    url = os.getenv("SUPABASE_URL")
    key = os.getenv("SUPABASE_KEY")
    if not url or not key:
        raise OSError("SUPABASE_URL and SUPABASE_KEY must be set in .env")

    from supabase import create_client

    client = create_client(url, key)

    # Fetch existing rows for duplicate checking
    print("  Checking for duplicates...")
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

    new_rows = [row for row in data if row.get(dedup_key, "") not in existing]
    skipped = len(data) - len(new_rows)
    if skipped:
        print(f"  Skipped {skipped} duplicate rows")

    if not new_rows:
        print("Done — no new rows to insert (all duplicates)")
        return

    batch_size = 500
    total = len(new_rows)
    inserted = 0

    for i in range(0, total, batch_size):
        batch = new_rows[i : i + batch_size]
        client.table(table_name).insert(batch).execute()
        inserted += len(batch)
        print(f"  Inserted {inserted}/{total} rows")

    print(f"Done — {inserted} new rows written to '{table_name}'")


def write_to_json(data: list[dict], filename: str, source_url: str | None = None):
    """
    Write scraped data to a JSON file inside scraped_data/.
    Merges with existing data if the file already exists — new rows from a
    different source URL are appended, not overwritten.
    """
    SCRAPED_DATA_DIR.mkdir(exist_ok=True)
    path = SCRAPED_DATA_DIR / filename

    existing = []
    if path.exists():
        with open(path, encoding="utf-8") as f:
            try:
                existing = json.load(f)
            except json.JSONDecodeError:
                existing = []

    if existing:
        # Deduplicate by comparing row content
        existing_set = {json.dumps(row, sort_keys=True) for row in existing}
        new_rows = [row for row in data if json.dumps(row, sort_keys=True) not in existing_set]
        if new_rows:
            merged = existing + new_rows
            print(f"  Merging {len(new_rows)} new rows with {len(existing)} existing rows")
        else:
            merged = existing
            print(f"  No new rows to add ({len(existing)} existing rows unchanged)")
    else:
        merged = data

    with open(path, "w", encoding="utf-8") as f:
        json.dump(merged, f, ensure_ascii=False, indent=2)
    print(f"Done — {len(merged)} total rows in {path}")


# ---------------------------------------------------------------------------
# Normalizer for JLPT grammar data
# ---------------------------------------------------------------------------


def normalize_grammar_row(row: dict) -> dict:
    """Clean up a raw grammar table row into a consistent schema."""
    normalized = {}

    for i, (k, v) in enumerate(row.items()):
        lower_k = k.lower().strip()
        val = v.strip() if isinstance(v, str) else v

        if lower_k == "#" or (i == 0 and val.isdigit()):
            normalized["number"] = int(val) if val.isdigit() else None
        elif "english" in lower_k or "grammar" in lower_k.replace("meaning", "") or i == 1:
            if "english" not in normalized:
                normalized["english"] = val
            else:
                normalized["meaning"] = val
        elif "japanese" in lower_k or i == 2:
            normalized["japanese"] = val
        elif "meaning" in lower_k or i == 3:
            normalized["meaning"] = val
        elif "level" in lower_k or i == 4:
            normalized["level"] = val.upper() if val else None

    return normalized


def normalize_kanji_row(row: dict) -> dict:
    """Clean up a raw kanji table row into the kanji DB schema."""
    return {
        "number": int(row["#"]) if row.get("#", "").isdigit() else None,
        "kanji": row.get("Kanji", "").strip(),
        "onyomi": row.get("Onyomi", "").strip() or None,
        "kunyomi": row.get("Kunyomi", "").strip() or None,
        "meaning": row.get("Kanji Meaning", "").strip(),
        "level": row.get("JLPT", "").strip().upper() or None,
    }


def detect_row_type(row: dict) -> str:
    """Detect whether a raw row is kanji or vocab based on its keys."""
    if "Kanji" in row:
        return "kanji"
    return "vocab"


# ---------------------------------------------------------------------------
# Main scraper
# ---------------------------------------------------------------------------


def scrape(
    url: str,
    max_pages: int = 50,
    delay: float = 1.5,
    table_index: int = 0,
) -> list[dict]:
    """Scrape all pages of a paginated table, return list of row dicts."""
    session = requests.Session()
    all_rows: list[dict] = []
    current_url = url
    page_num = 0

    while current_url and page_num < max_pages:
        page_num += 1
        print(f"Scraping page {page_num}: {current_url}")

        soup = fetch_page(current_url, session)
        tables = extract_tables(soup)

        if not tables:
            print(f"  No tables found on page {page_num}, stopping.")
            break

        idx = min(table_index, len(tables) - 1)
        table = tables[idx]
        rows = table_to_dicts(table)
        print(f"  Found {len(rows)} rows (table {idx + 1}/{len(tables)})")
        all_rows.extend(rows)

        next_url = detect_next_page(soup, current_url)
        if next_url == current_url:
            break
        current_url = next_url

        if current_url:
            time.sleep(delay)

    print(f"\nTotal: {len(all_rows)} rows across {page_num} pages")
    return all_rows


def load_from_json(path: str) -> list[dict]:
    """Load data from a local JSON file."""
    file_path = Path(path)
    if not file_path.exists():
        print(f"Error: file not found: {path}")
        sys.exit(1)
    with open(file_path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        print("Error: JSON file must contain an array of objects")
        sys.exit(1)
    print(f"Loaded {len(data)} rows from {path}")
    return data


def main():
    parser = argparse.ArgumentParser(description="Dynamic table scraper")
    parser.add_argument(
        "--url",
        default="https://jlptsensei.com/complete-jlpt-grammar-list/",
        help="URL to scrape",
    )
    parser.add_argument(
        "--input",
        default=None,
        help="Load data from a local JSON file instead of scraping",
    )
    parser.add_argument(
        "--output",
        choices=["supabase", "json", "auto"],
        default="auto",
        help="Output target (auto = supabase if configured, else json)",
    )
    parser.add_argument("--max-pages", type=int, default=50)
    parser.add_argument("--delay", type=float, default=1.5, help="Delay between fetches")
    parser.add_argument("--table-index", type=int, default=0, help="Table to extract (0-based)")
    parser.add_argument("--table-name", default=None, help="Supabase table name")
    parser.add_argument("--json-file", default=None, help="Output JSON filename")
    parser.add_argument("--normalize", action="store_true", help="Normalize grammar columns")
    args = parser.parse_args()

    if args.input:
        raw_data = load_from_json(args.input)
    else:
        raw_data = scrape(args.url, args.max_pages, args.delay, args.table_index)

    if not raw_data:
        print("No data found.")
        sys.exit(1)

    if args.normalize:
        data = [normalize_grammar_row(r) for r in raw_data]
    else:
        data = raw_data

    # Decide output
    table_name = args.table_name or os.getenv("SUPABASE_TABLE", "vocab")
    use_supabase = args.output == "supabase" or (
        args.output == "auto" and os.getenv("SUPABASE_URL") and os.getenv("SUPABASE_KEY")
    )

    if use_supabase:
        print(f"\nWriting to Supabase table '{table_name}'...")
        write_to_supabase(data, table_name)
    else:
        if args.output == "supabase":
            print("Supabase credentials not found in .env, falling back to JSON.")
        json_file = args.json_file or filename_from_url(args.url)
        write_to_json(data, json_file, source_url=args.url)


if __name__ == "__main__":
    main()

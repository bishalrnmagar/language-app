# Nihongo - JLPT Grammar Study Tracker

A JLPT grammar study tracker built with FastAPI and Supabase. Scrapes grammar data from the web, tracks your study progress, and generates weekly quizzes from what you've learned.

## Features

- **REST API** - FastAPI backend with auto-generated docs at `/docs`
- **Vocab scraper** - Scrapes JLPT grammar tables (N1-N5) with automatic pagination, or loads from local JSON files
- **Duplicate detection** - Automatically skips rows that already exist in Supabase or JSON output
- **Study tracking** - Mark grammar points as read/studied, track review counts
- **Weekly quizzes** - Auto-generated from vocab you studied that week
- **Auth** - Google, GitHub, and other OAuth providers via Supabase Auth
- **Row Level Security** - Each user can only access their own data

## Project Structure

```
nihongo/
├── app/
│   ├── main.py             # FastAPI entry point + CORS
│   ├── config.py           # Pydantic Settings (env vars)
│   ├── database.py         # Supabase client
│   ├── dependencies.py     # Auth dependency (JWT validation)
│   ├── routers/
│   │   ├── auth.py         # Sign-up, sign-in, OAuth, profile
│   │   ├── vocab.py        # List and get vocab items
│   │   ├── progress.py     # Mark as read, study history, stats
│   │   └── quiz.py         # Generate, answer, complete, history
│   ├── schemas/
│   │   ├── auth.py         # Auth request/response models
│   │   ├── vocab.py        # Vocab models
│   │   ├── progress.py     # Progress models
│   │   └── quiz.py         # Quiz models
│   └── services/
│       ├── progress.py     # Progress business logic
│       └── quiz.py         # Quiz business logic
├── scraper/
│   └── scraper.py          # Web scraper CLI tool
├── scraped_data/            # JSON output files (one per URL)
├── supabase/
│   └── migrations/
│       └── 001_initial_schema.sql
├── .env.example
├── .gitignore
└── pyproject.toml
```

## Database Schema

| Table | Purpose |
|-------|---------|
| `vocab` | Scraped JLPT grammar data (english, japanese, meaning, level) |
| `profiles` | User profiles, auto-created on sign-up via trigger |
| `user_vocab_progress` | Tracks which vocab a user has studied and when |
| `quizzes` | Weekly quiz records with scores |
| `quiz_questions` | Individual questions within a quiz |

## Setup

### 1. Install dependencies

```bash
uv sync
```

### 2. Create a Supabase project

Go to [supabase.com](https://supabase.com) and create a new project.

### 3. Run the database migration

Copy the contents of `supabase/migrations/001_initial_schema.sql` into **Supabase Dashboard > SQL Editor > New Query** and run it.

### 4. Enable OAuth providers

Go to **Supabase Dashboard > Authentication > Providers** and enable the providers you want (Google, GitHub, etc.). Each provider requires OAuth credentials from their respective developer console.

### 5. Configure environment variables

```bash
cp .env.example .env
```

Fill in your values:

```env
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_KEY=your-anon-key
SUPABASE_TABLE=vocab
OAUTH_REDIRECT_URL=http://localhost:3000/auth/callback
```

### 6. Seed vocab data

```bash
python -m scraper.scraper --normalize --output supabase
```

To save as JSON instead (files go to `scraped_data/`):

```bash
python -m scraper.scraper --normalize --output json
```

To load from a local JSON file into Supabase:

```bash
python -m scraper.scraper --input scraped_data/complete_jlpt_grammar_list.json --normalize --output supabase
```

### 7. Run the API

```bash
uvicorn app.main:app --reload
```

API docs available at `http://localhost:8000/docs`.

## API Endpoints

### Auth

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/signup` | Register with email/password |
| POST | `/auth/signin` | Sign in with email/password |
| POST | `/auth/oauth` | Get OAuth URL (Google, GitHub, etc.) |
| POST | `/auth/signout` | Sign out |
| GET | `/auth/me` | Get current user |
| GET | `/auth/profile` | Get user profile |
| PATCH | `/auth/profile` | Update profile (display_name, preferred_level) |

### Vocab

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/vocab/` | List vocab (filter by level, paginate) |
| GET | `/vocab/{id}` | Get single vocab item |

### Progress

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/progress/read` | Mark a vocab item as studied |
| GET | `/progress/` | Get all studied vocab (filter by level) |
| GET | `/progress/stats` | Get study stats (total, by level) |

### Quiz

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/quiz/generate` | Generate a weekly quiz |
| POST | `/quiz/answer` | Submit an answer |
| POST | `/quiz/{id}/complete` | Finalize quiz and get score |
| GET | `/quiz/history` | Past completed quizzes |
| GET | `/quiz/pending` | Resume an incomplete quiz |

All endpoints except `/auth/signup`, `/auth/signin`, `/auth/oauth`, and `/health` require a `Authorization: Bearer <token>` header.

## Scraper Options

```bash
python -m scraper.scraper --help
```

| Flag | Default | Description |
|------|---------|-------------|
| `--url` | jlptsensei.com grammar list | URL to scrape |
| `--input` | — | Load from a local JSON file instead of scraping |
| `--output` | `auto` | `supabase`, `json`, or `auto` |
| `--max-pages` | `50` | Max pages to follow |
| `--delay` | `1.5` | Seconds between page fetches |
| `--table-index` | `0` | Which table on the page (0-based) |
| `--table-name` | env `SUPABASE_TABLE` | Supabase table to write to |
| `--json-file` | auto from URL | Output filename (auto-derived from URL if omitted) |
| `--normalize` | off | Normalize grammar columns to consistent schema |

Each URL produces its own JSON file in `scraped_data/`. Running the scraper again for the same URL merges new rows instead of overwriting.

Duplicate detection is built in — when writing to Supabase, existing rows are checked by `english` + `japanese` match and skipped. When writing to JSON, rows are deduplicated by content. This makes it safe to re-run imports without creating duplicates.

## License

MIT

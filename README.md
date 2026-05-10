# Nihongo - JLPT Study Tracker

A full-stack JLPT study tracker. Browse vocabulary and kanji (N5–N1), track study progress, take MCQ quizzes, and monitor your learning over time.

## Stack

- **Backend** — FastAPI + Supabase (Python 3.13)
- **Frontend** — Next.js 16 + Tailwind v4 + shadcn/ui
- **Auth** — Email/password via Supabase Auth (JWT)
- **Database** — PostgreSQL (Supabase) with Row Level Security
- **Data** — 1,500+ vocab and 1,300+ kanji scraped from JLPT Sensei

## Features

- Browse vocab and kanji by JLPT level with pagination
- Mark items as studied (optimistic UI updates)
- MCQ quizzes generated from vocab + kanji studied that week
- Quiz history with score tracking
- Dashboard with study stats and level breakdowns
- Profile page with display name and preferred level
- Dark mode with system preference detection
- Mobile-responsive with slide-out navigation
- SWR client-side caching (30s dedup, keep previous data)
- Middleware route protection (server + client)

## Project Structure

```
nihongo/
├── app/                        # FastAPI backend
│   ├── main.py                 # Entry point + CORS
│   ├── config.py               # Pydantic Settings
│   ├── database.py             # Supabase client
│   ├── dependencies.py         # Auth dependency (JWT)
│   ├── routers/
│   │   ├── auth.py             # Signup, signin, signout, profile
│   │   ├── vocab.py            # List/get vocab items
│   │   ├── kanji.py            # List/get kanji items
│   │   ├── progress.py         # Mark as read, stats (vocab + kanji)
│   │   └── quiz.py             # Generate, answer, complete, history
│   ├── schemas/                # Pydantic request/response models
│   └── services/               # Business logic
├── frontend/                   # Next.js app
│   └── src/
│       ├── app/                # App Router pages
│       │   ├── (auth)/         # Login, signup
│       │   └── (main)/         # Dashboard, vocab, kanji, quiz, profile
│       ├── components/         # UI components (nav, auth-provider, etc.)
│       ├── hooks/              # useAuth, useApi, SWR hooks
│       └── lib/                # API client, types
├── scraper/                    # JLPT data scraper
│   └── scrape_all.py           # Batch scraper for all levels
├── supabase/migrations/        # SQL migration files
└── pyproject.toml
```

## Database Schema

| Table | Purpose |
|-------|---------|
| `vocab` | JLPT vocabulary (english, japanese, meaning, level) |
| `kanji` | JLPT kanji (kanji, onyomi, kunyomi, meaning, level) |
| `profiles` | User profiles, auto-created on signup |
| `user_vocab_progress` | Tracks vocab study progress per user |
| `user_kanji_progress` | Tracks kanji study progress per user |
| `quizzes` | Quiz records with scores |
| `quiz_questions` | Questions (vocab or kanji) within a quiz |

## Setup

### Backend

```bash
# Install dependencies
uv sync

# Configure environment
cp .env.example .env
# Fill in SUPABASE_URL and SUPABASE_KEY

# Run database migrations (in Supabase SQL Editor)
# 1. supabase/migrations/001_initial_schema.sql
# 2. supabase/migrations/002_kanji_table.sql
# 3. supabase/migrations/003_quiz_kanji_support.sql

# Seed data
python -m scraper.scrape_all

# Start API
uvicorn app.main:app --reload --port 8002
```

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Configure environment
echo "NEXT_PUBLIC_API_URL=http://localhost:8002" > .env.local

# Start dev server
npm run dev
```

## API Endpoints

### Auth

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/auth/signup` | Register with email/password |
| POST | `/auth/signin` | Sign in |
| POST | `/auth/signout` | Sign out |
| GET | `/auth/me` | Current user |
| GET | `/auth/profile` | Get profile |
| PATCH | `/auth/profile` | Update profile |

### Vocab & Kanji

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/vocab/` | List vocab (filter by level, paginate) |
| GET | `/vocab/{id}` | Get single vocab |
| GET | `/kanji/` | List kanji (filter by level, paginate) |
| GET | `/kanji/{id}` | Get single kanji |

### Progress

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/progress/read` | Mark vocab as studied |
| POST | `/progress/kanji/read` | Mark kanji as studied |
| GET | `/progress/` | Studied vocab list |
| GET | `/progress/kanji` | Studied kanji list |
| GET | `/progress/stats` | Study stats (vocab + kanji) |

### Quiz

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/quiz/generate` | Generate MCQ quiz (vocab + kanji) |
| POST | `/quiz/answer` | Submit answer |
| POST | `/quiz/{id}/complete` | Finalize and score |
| GET | `/quiz/history` | Past quizzes |
| GET | `/quiz/pending` | Resume incomplete quiz |

All endpoints except auth require `Authorization: Bearer <token>`.

## License

MIT

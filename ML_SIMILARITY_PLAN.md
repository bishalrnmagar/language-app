# ML Similarity — Implementation Plan

Approach for finding similar kanji and vocab items using multilingual embeddings + pgvector, with radical decomposition as a supplementary layer.

## Architecture Overview

```
scraped JSON
    |
    v
embedding pipeline (sentence-transformers, local)
    |
    v
pgvector columns in Supabase (kanji.embedding, vocab.embedding)
    |
    v
FastAPI endpoints: GET /vocab/{id}/similar, GET /kanji/{id}/similar
    |
    v
(kanji only) radical decomposition lookup for structural similarity
```

## Phase 1 — Embeddings + pgvector

### Model

- `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`
- 384 dimensions, runs locally, no API key needed
- Supports both English and Japanese text
- Small enough to run on CPU in seconds for 1548 items

### What gets embedded

| Table | Text to embed | Rationale |
|---|---|---|
| vocab | `"{english} {japanese} {meaning}"` | Captures both the word and its definition for semantic matching |
| kanji | `"{kanji} {meaning} {onyomi} {kunyomi}"` | Combines character, meaning, and readings into one vector |

### Supabase setup

```sql
-- Enable pgvector extension (run once in SQL Editor)
create extension if not exists vector;

-- Add embedding columns
alter table public.vocab add column embedding vector(384);
alter table public.kanji add column embedding vector(384);

-- Create indexes for fast similarity search (IVFFlat for small datasets)
create index idx_vocab_embedding on public.vocab
    using ivfflat (embedding vector_cosine_ops) with (lists = 10);

create index idx_kanji_embedding on public.kanji
    using ivfflat (embedding vector_cosine_ops) with (lists = 10);
```

### Embedding generation script

A one-time script that:
1. Reads all rows from `vocab` and `kanji` tables
2. Builds text strings as described above
3. Generates embeddings using sentence-transformers
4. Updates each row with its embedding vector

Dependencies to add:
```
sentence-transformers
torch (cpu-only variant is fine)
```

### Similarity query

```sql
-- Find 5 most similar vocab items to vocab id 42
select id, english, japanese, meaning, level,
       1 - (embedding <=> (select embedding from vocab where id = 42)) as similarity
from vocab
where id != 42
order by embedding <=> (select embedding from vocab where id = 42)
limit 5;
```

### API endpoints

```
GET /vocab/{vocab_id}/similar?limit=5
GET /kanji/{kanji_id}/similar?limit=5
```

Returns a list of similar items ranked by cosine similarity score (0-1).

## Phase 2 — Radical Decomposition (Kanji only)

### Data source

- KRADFILE — maps each kanji to its component radicals
- Free, public domain, ~6,000 kanji covered
- Example: `語 : 五 口 言` and `話 : 口 言 舌`

### Storage

```sql
create table public.kanji_radicals (
    kanji_id    int not null references public.kanji (id) on delete cascade,
    radical     text not null,
    primary key (kanji_id, radical)
);

create index idx_kanji_radicals_radical on public.kanji_radicals (radical);
```

### Similarity calculation

Jaccard similarity between radical sets:

```
similarity(A, B) = |radicals(A) intersection radicals(B)| / |radicals(A) union radicals(B)|
```

This can be computed in SQL or precomputed into a similarity table.

### API endpoint

```
GET /kanji/{kanji_id}/related?limit=5&method=radical
```

Returns kanji sharing the most radicals with the given kanji.

## Phase 3 — Combined ranking (optional)

Blend both signals for kanji:

```
final_score = (0.7 * embedding_similarity) + (0.3 * radical_similarity)
```

Weights can be tuned based on user feedback.

## Dependencies

```
sentence-transformers>=3.0.0
torch>=2.0.0  # cpu variant
```

## Notes

- Dataset is small (1548 items) — embedding generation is a one-time batch job, not a runtime cost
- pgvector IVFFlat index requires the table to have data before creating the index. Create the index after running the embedding script, or use HNSW index type which doesn't have this limitation
- Supabase free plan supports pgvector — no plan upgrade needed
- Re-run embedding script whenever new items are added to keep vectors up to date

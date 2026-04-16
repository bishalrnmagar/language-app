-- ============================================================================
-- 002_kanji_table.sql
-- Kanji table for storing scraped JLPT kanji data
-- Run this in Supabase SQL Editor (Dashboard > SQL Editor > New Query)
-- ============================================================================

-- ============================================================================
-- 1. KANJI TABLE — stores scraped JLPT kanji data
-- ============================================================================
create table public.kanji (
    id              serial primary key,
    number          int,
    kanji           text not null unique,
    onyomi          text,
    kunyomi         text,
    meaning         text not null,
    level           text check (level in ('N1', 'N2', 'N3', 'N4', 'N5'))
);

create index idx_kanji_level on public.kanji (level);

-- ============================================================================
-- 2. ROW LEVEL SECURITY
-- ============================================================================
alter table public.kanji enable row level security;

-- KANJI: readable by all authenticated users (public study material)
create policy "Kanji is readable by authenticated users"
    on public.kanji for select
    to authenticated
    using (true);

-- ============================================================================
-- 3. USER KANJI PROGRESS — tracks what kanji a user has studied
-- ============================================================================
create table public.user_kanji_progress (
    id              uuid primary key default gen_random_uuid(),
    user_id         uuid not null references auth.users (id) on delete cascade,
    kanji_id        int not null references public.kanji (id) on delete cascade,
    read_at         timestamptz default now(),
    times_reviewed  int default 0,
    last_quiz_score int,

    unique (user_id, kanji_id)
);

create index idx_kanji_progress_user on public.user_kanji_progress (user_id);
create index idx_kanji_progress_read_at on public.user_kanji_progress (user_id, read_at);

-- ============================================================================
-- 4. RLS for user_kanji_progress
-- ============================================================================
alter table public.user_kanji_progress enable row level security;

create policy "Users can read own kanji progress"
    on public.user_kanji_progress for select
    to authenticated
    using (auth.uid() = user_id);

create policy "Users can insert own kanji progress"
    on public.user_kanji_progress for insert
    to authenticated
    with check (auth.uid() = user_id);

create policy "Users can update own kanji progress"
    on public.user_kanji_progress for update
    to authenticated
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

create policy "Users can delete own kanji progress"
    on public.user_kanji_progress for delete
    to authenticated
    using (auth.uid() = user_id);

-- ============================================================================
-- 5. RPC — increment kanji review count
-- ============================================================================
create or replace function public.increment_kanji_review_count(p_user_id uuid, p_kanji_id int)
returns void
language plpgsql
security definer set search_path = ''
as $$
begin
    -- Prevent users from modifying another user's progress
    if auth.uid() is distinct from p_user_id then
        raise exception 'Not authorized';
    end if;

    update public.user_kanji_progress
    set times_reviewed = times_reviewed + 1
    where user_id = p_user_id and kanji_id = p_kanji_id;
end;
$$;

-- ============================================================================
-- 6. FUNCTION PERMISSIONS — restrict RPC to authenticated users only
-- ============================================================================
revoke execute on function public.increment_kanji_review_count(uuid, int) from anon;

-- ============================================================================
-- 001_initial_schema.sql
-- Full schema for Nihongo study tracker: vocab, profiles, progress, quizzes
-- Run this in Supabase SQL Editor (Dashboard > SQL Editor > New Query)
-- ============================================================================

-- ============================================================================
-- 1. VOCAB TABLE — stores scraped JLPT grammar data
-- ============================================================================
create table public.vocab (
    id          serial primary key,
    number      int,
    english     text not null,
    japanese    text not null,
    meaning     text,
    level       text check (level in ('N1', 'N2', 'N3', 'N4', 'N5'))
);

create index idx_vocab_level on public.vocab (level);

-- ============================================================================
-- 2. PROFILES TABLE — extends auth.users with app-specific data
-- ============================================================================
create table public.profiles (
    id              uuid primary key references auth.users (id) on delete cascade,
    display_name    text,
    avatar_url      text,
    preferred_level text check (preferred_level in ('N1', 'N2', 'N3', 'N4', 'N5')),
    created_at      timestamptz default now()
);

-- Auto-create a profile row when a new user signs up
create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer set search_path = ''
as $$
begin
    insert into public.profiles (id, display_name, avatar_url)
    values (
        new.id,
        coalesce(new.raw_user_meta_data ->> 'full_name', new.raw_user_meta_data ->> 'name', ''),
        coalesce(new.raw_user_meta_data ->> 'avatar_url', new.raw_user_meta_data ->> 'picture', '')
    );
    return new;
end;
$$;

create trigger on_auth_user_created
    after insert on auth.users
    for each row execute function public.handle_new_user();

-- ============================================================================
-- 3. USER VOCAB PROGRESS — tracks what a user has studied
-- ============================================================================
create table public.user_vocab_progress (
    id              uuid primary key default gen_random_uuid(),
    user_id         uuid not null references auth.users (id) on delete cascade,
    vocab_id        int not null references public.vocab (id) on delete cascade,
    read_at         timestamptz default now(),
    times_reviewed  int default 0,
    last_quiz_score int,

    unique (user_id, vocab_id)
);

create index idx_progress_user on public.user_vocab_progress (user_id);
create index idx_progress_read_at on public.user_vocab_progress (user_id, read_at);

-- ============================================================================
-- 4. QUIZZES — weekly quiz records
-- ============================================================================
create table public.quizzes (
    id              uuid primary key default gen_random_uuid(),
    user_id         uuid not null references auth.users (id) on delete cascade,
    created_at      timestamptz default now(),
    week_start      date not null,
    score           int,
    total_questions  int not null,
    completed_at    timestamptz
);

create index idx_quizzes_user on public.quizzes (user_id);
create index idx_quizzes_week on public.quizzes (user_id, week_start);

-- ============================================================================
-- 5. QUIZ QUESTIONS — individual questions in a quiz
-- ============================================================================
create table public.quiz_questions (
    id          uuid primary key default gen_random_uuid(),
    quiz_id     uuid not null references public.quizzes (id) on delete cascade,
    vocab_id    int not null references public.vocab (id) on delete cascade,
    user_answer text,
    is_correct  boolean
);

create index idx_quiz_questions_quiz on public.quiz_questions (quiz_id);

-- ============================================================================
-- 6. RPC FUNCTIONS
-- ============================================================================

-- Increment review count (called after upsert in progress tracking)
create or replace function public.increment_review_count(p_user_id uuid, p_vocab_id int)
returns void
language plpgsql
security definer set search_path = ''
as $$
begin
    -- Prevent users from modifying another user's progress
    if auth.uid() is distinct from p_user_id then
        raise exception 'Not authorized';
    end if;

    update public.user_vocab_progress
    set times_reviewed = times_reviewed + 1
    where user_id = p_user_id and vocab_id = p_vocab_id;
end;
$$;

-- ============================================================================
-- 7. ROW LEVEL SECURITY
-- ============================================================================

-- Enable RLS on all tables
alter table public.vocab enable row level security;
alter table public.profiles enable row level security;
alter table public.user_vocab_progress enable row level security;
alter table public.quizzes enable row level security;
alter table public.quiz_questions enable row level security;

-- VOCAB: readable by all authenticated users (public study material)
create policy "Vocab is readable by authenticated users"
    on public.vocab for select
    to authenticated
    using (true);

-- PROFILES: users can read and update only their own profile
create policy "Users can read own profile"
    on public.profiles for select
    to authenticated
    using (auth.uid() = id);

create policy "Users can update own profile"
    on public.profiles for update
    to authenticated
    using (auth.uid() = id)
    with check (auth.uid() = id);

-- USER_VOCAB_PROGRESS: full CRUD scoped to own data
create policy "Users can read own progress"
    on public.user_vocab_progress for select
    to authenticated
    using (auth.uid() = user_id);

create policy "Users can insert own progress"
    on public.user_vocab_progress for insert
    to authenticated
    with check (auth.uid() = user_id);

create policy "Users can update own progress"
    on public.user_vocab_progress for update
    to authenticated
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

create policy "Users can delete own progress"
    on public.user_vocab_progress for delete
    to authenticated
    using (auth.uid() = user_id);

-- QUIZZES: scoped to own data
create policy "Users can read own quizzes"
    on public.quizzes for select
    to authenticated
    using (auth.uid() = user_id);

create policy "Users can insert own quizzes"
    on public.quizzes for insert
    to authenticated
    with check (auth.uid() = user_id);

create policy "Users can update own quizzes"
    on public.quizzes for update
    to authenticated
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

-- QUIZ_QUESTIONS: scoped via quiz ownership
create policy "Users can read own quiz questions"
    on public.quiz_questions for select
    to authenticated
    using (
        quiz_id in (
            select id from public.quizzes where user_id = auth.uid()
        )
    );

create policy "Users can insert own quiz questions"
    on public.quiz_questions for insert
    to authenticated
    with check (
        quiz_id in (
            select id from public.quizzes where user_id = auth.uid()
        )
    );

create policy "Users can update own quiz questions"
    on public.quiz_questions for update
    to authenticated
    using (
        quiz_id in (
            select id from public.quizzes where user_id = auth.uid()
        )
    )
    with check (
        quiz_id in (
            select id from public.quizzes where user_id = auth.uid()
        )
    );

-- ============================================================================
-- 8. FUNCTION PERMISSIONS — restrict RPC to authenticated users only
-- ============================================================================
revoke execute on function public.increment_review_count(uuid, int) from anon;
revoke execute on function public.handle_new_user() from anon, authenticated;

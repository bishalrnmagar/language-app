-- ============================================================================
-- 003_quiz_kanji_support.sql
-- Add kanji support to quiz questions
-- Run this in Supabase SQL Editor (Dashboard > SQL Editor > New Query)
-- ============================================================================

-- Allow quiz questions to reference kanji instead of vocab
ALTER TABLE public.quiz_questions
  ADD COLUMN question_type text DEFAULT 'vocab',
  ADD COLUMN kanji_id int REFERENCES public.kanji(id) ON DELETE CASCADE;

-- vocab_id is no longer required (kanji questions won't have one)
ALTER TABLE public.quiz_questions ALTER COLUMN vocab_id DROP NOT NULL;

-- Index for kanji question lookups
CREATE INDEX idx_quiz_questions_kanji ON public.quiz_questions (kanji_id) WHERE kanji_id IS NOT NULL;

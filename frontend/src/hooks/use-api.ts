"use client";

import useSWR, { type SWRConfiguration } from "swr";
import { useAuth } from "./use-auth";
import { createApiClient } from "@/lib/api";
import type {
  KanjiItem,
  PaginatedResponse,
  ProgressStats,
  Quiz,
  VocabItem,
} from "@/lib/types";

export function useApi() {
  const { token } = useAuth();
  return createApiClient(token);
}

const defaultConfig: SWRConfiguration = {
  revalidateOnFocus: false,
  dedupingInterval: 30_000,
  keepPreviousData: true,
};

export function useVocabList(level: string, limit: number, offset: number) {
  const api = useApi();
  const { token } = useAuth();
  return useSWR<PaginatedResponse<VocabItem>>(
    token ? ["vocab", level, limit, offset] : null,
    () => api.vocab.list(level, limit, offset),
    defaultConfig,
  );
}

export function useKanjiList(level: string, limit: number, offset: number) {
  const api = useApi();
  const { token } = useAuth();
  return useSWR<PaginatedResponse<KanjiItem>>(
    token ? ["kanji", level, limit, offset] : null,
    () => api.kanji.list(level, limit, offset),
    defaultConfig,
  );
}

export function useVocabProgress(level?: string) {
  const api = useApi();
  const { token } = useAuth();
  return useSWR<{ data: Array<{ vocab_id: number }> }>(
    token ? ["progress-vocab", level] : null,
    () => api.progress.list(level) as Promise<{ data: Array<{ vocab_id: number }> }>,
    defaultConfig,
  );
}

export function useKanjiProgress(level?: string) {
  const api = useApi();
  const { token } = useAuth();
  return useSWR<{ data: Array<{ kanji_id: number }> }>(
    token ? ["progress-kanji", level] : null,
    () => api.progress.kanjiList(level),
    defaultConfig,
  );
}

export function useProgressStats() {
  const api = useApi();
  const { token } = useAuth();
  return useSWR<ProgressStats>(
    token ? "progress-stats" : null,
    () => api.progress.stats(),
    defaultConfig,
  );
}

export function usePendingQuiz() {
  const api = useApi();
  const { token } = useAuth();
  return useSWR<{ data: Quiz | null; message?: string }>(
    token ? "quiz-pending" : null,
    () => api.quiz.pending(),
    defaultConfig,
  );
}

export function useProfile() {
  const api = useApi();
  const { token } = useAuth();
  return useSWR<Record<string, unknown>>(
    token ? "profile" : null,
    () => api.auth.profile(),
    defaultConfig,
  );
}

export function useQuizHistory(limit = 10) {
  const api = useApi();
  const { token } = useAuth();
  return useSWR<{ data: Quiz[] }>(
    token ? ["quiz-history", limit] : null,
    () => api.quiz.history(limit),
    defaultConfig,
  );
}

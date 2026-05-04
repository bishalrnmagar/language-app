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

function useApi() {
  const { token } = useAuth();
  return createApiClient(token);
}

const defaultConfig: SWRConfiguration = {
  revalidateOnFocus: false,
  dedupingInterval: 30_000,
  keepPreviousData: true,
};

export function useVocabList(level: string, limit: number, offset: number) {
  const { token } = useAuth();
  return useSWR<PaginatedResponse<VocabItem>>(
    token ? ["vocab", level, limit, offset] : null,
    () => createApiClient(token).vocab.list(level, limit, offset),
    defaultConfig,
  );
}

export function useKanjiList(level: string, limit: number, offset: number) {
  const { token } = useAuth();
  return useSWR<PaginatedResponse<KanjiItem>>(
    token ? ["kanji", level, limit, offset] : null,
    () => createApiClient(token).kanji.list(level, limit, offset),
    defaultConfig,
  );
}

export function useVocabProgress(level?: string) {
  const { token } = useAuth();
  return useSWR<{ data: Array<{ vocab_id: number }> }>(
    token ? ["progress-vocab", level] : null,
    () => createApiClient(token).progress.list(level) as Promise<{ data: Array<{ vocab_id: number }> }>,
    defaultConfig,
  );
}

export function useKanjiProgress(level?: string) {
  const { token } = useAuth();
  return useSWR<{ data: Array<{ kanji_id: number }> }>(
    token ? ["progress-kanji", level] : null,
    () => createApiClient(token).progress.kanjiList(level),
    defaultConfig,
  );
}

export function useProgressStats() {
  const { token } = useAuth();
  return useSWR<ProgressStats>(
    token ? "progress-stats" : null,
    () => createApiClient(token).progress.stats(),
    defaultConfig,
  );
}

export function usePendingQuiz() {
  const { token } = useAuth();
  return useSWR<{ data: Quiz | null; message?: string }>(
    token ? "quiz-pending" : null,
    () => createApiClient(token).quiz.pending(),
    defaultConfig,
  );
}

export function useQuizHistory(limit = 10) {
  const { token } = useAuth();
  return useSWR<{ data: Quiz[] }>(
    token ? ["quiz-history", limit] : null,
    () => createApiClient(token).quiz.history(limit),
    defaultConfig,
  );
}

export { useApi };

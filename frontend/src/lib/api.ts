import type {
  AuthResponse,
  KanjiItem,
  PaginatedResponse,
  ProgressStats,
  Quiz,
  QuizQuestion,
  QuizResult,
  User,
  VocabItem,
} from "./types";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8002";

class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string | null,
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_URL}${path}`, { ...options, headers });

  if (!res.ok) {
    if (res.status === 401 && typeof window !== "undefined") {
      localStorage.removeItem("nihongo_token");
      localStorage.removeItem("nihongo_refresh");
      document.cookie = "nihongo_token=; path=/; max-age=0";
      if (window.location.pathname !== "/login") {
        window.location.href = "/login";
      }
      throw new ApiError(401, "Session expired");
    }
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new ApiError(res.status, body.detail || res.statusText);
  }

  return res.json();
}

export function createApiClient(token: string | null) {
  const get = <T>(path: string) => request<T>(path, {}, token);
  const post = <T>(path: string, body?: unknown) =>
    request<T>(path, { method: "POST", body: JSON.stringify(body) }, token);
  const patch = <T>(path: string, body?: unknown) =>
    request<T>(path, { method: "PATCH", body: JSON.stringify(body) }, token);

  return {
    auth: {
      signUp: (email: string, password: string) =>
        post<AuthResponse>("/auth/signup", { email, password }),
      signIn: (email: string, password: string) =>
        post<AuthResponse>("/auth/signin", { email, password }),
      signOut: () => post<{ message: string }>("/auth/signout"),
      me: () => get<{ user: User }>("/auth/me"),
      profile: () => get<Record<string, unknown>>("/auth/profile"),
      updateProfile: (data: { display_name?: string; avatar_url?: string; preferred_level?: string }) =>
        patch<Record<string, unknown>>("/auth/profile", data),
    },
    vocab: {
      list: (level?: string, limit = 50, offset = 0) => {
        const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
        if (level) params.set("level", level);
        return get<PaginatedResponse<VocabItem>>(`/vocab/?${params}`);
      },
      get: (id: number) => get<VocabItem>(`/vocab/${id}`),
    },
    kanji: {
      list: (level?: string, limit = 50, offset = 0) => {
        const params = new URLSearchParams({ limit: String(limit), offset: String(offset) });
        if (level) params.set("level", level);
        return get<PaginatedResponse<KanjiItem>>(`/kanji/?${params}`);
      },
      get: (id: number) => get<KanjiItem>(`/kanji/${id}`),
    },
    progress: {
      markRead: (vocab_id: number) =>
        post<{ data: unknown[] }>("/progress/read", { vocab_id }),
      markKanjiRead: (kanji_id: number) =>
        post<{ data: unknown[] }>("/progress/kanji/read", { kanji_id }),
      list: (level?: string) => {
        const params = new URLSearchParams();
        if (level) params.set("level", level);
        return get<{ data: unknown[] }>(`/progress/?${params}`);
      },
      kanjiList: (level?: string) => {
        const params = new URLSearchParams();
        if (level) params.set("level", level);
        return get<{ data: Array<{ kanji_id: number }> }>(`/progress/kanji?${params}`);
      },
      stats: () => get<ProgressStats>("/progress/stats"),
    },
    quiz: {
      generate: (num_questions = 10) =>
        post<Quiz>("/quiz/generate", { num_questions }),
      answer: (question_id: string, user_answer: string, correct_answer: string) =>
        post<QuizQuestion>("/quiz/answer", { question_id, user_answer, correct_answer }),
      complete: (quiz_id: string) =>
        post<QuizResult>(`/quiz/${quiz_id}/complete`),
      pending: () => get<{ data: Quiz | null; message?: string }>("/quiz/pending"),
      history: (limit = 10) => get<{ data: Quiz[] }>(`/quiz/history?limit=${limit}`),
    },
  };
}

export { ApiError };

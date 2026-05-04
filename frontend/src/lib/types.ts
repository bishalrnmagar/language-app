export interface User {
  id: string;
  email: string;
  user_metadata?: Record<string, unknown>;
}

export interface Session {
  access_token: string;
  refresh_token: string;
}

export interface AuthResponse {
  user: User;
  session: Session;
}

export interface VocabItem {
  id: number;
  number: number | null;
  english: string;
  japanese: string;
  meaning: string | null;
  level: string | null;
}

export interface KanjiItem {
  id: number;
  number: number | null;
  kanji: string;
  onyomi: string | null;
  kunyomi: string | null;
  meaning: string;
  level: string | null;
}


export interface ProgressStats {
  total_studied: number;
  by_level: Record<string, number>;
  kanji_studied: number;
  kanji_by_level: Record<string, number>;
}

export interface PaginatedResponse<T> {
  data: T[];
  count: number;
}

export interface QuizQuestion {
  id: string;
  quiz_id: string;
  question_type?: "vocab" | "kanji";
  vocab_id?: number;
  kanji_id?: number;
  vocab?: VocabItem;
  kanji?: KanjiItem;
  display?: string;
  correct_answer?: string;
  choices?: string[];
  user_answer?: string;
  is_correct?: boolean;
}

export interface Quiz {
  id: string;
  user_id: string;
  week_start: string;
  total_questions: number;
  score: number | null;
  completed_at: string | null;
  questions?: QuizQuestion[];
}

export interface QuizResult {
  quiz_id: string;
  score: number;
  total: number;
  percentage: number;
}

export type JLPTLevel = "N5" | "N4" | "N3" | "N2" | "N1";

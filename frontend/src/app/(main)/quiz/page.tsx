"use client";

import { useEffect, useState } from "react";
import { useAuth } from "@/hooks/use-auth";
import { usePendingQuiz, useQuizHistory } from "@/hooks/use-api";
import { createApiClient } from "@/lib/api";
import type { Quiz, QuizQuestion, QuizResult } from "@/lib/types";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { toast } from "sonner";

type Stage = "start" | "answering" | "results";

interface LocalAnswer {
  questionId: string;
  questionType: "vocab" | "kanji";
  selected: string;
  correctAnswer: string;
  displayWord: string;
}

export default function QuizPage() {
  const { token } = useAuth();
  const { data: pendingData } = usePendingQuiz();
  const { data: historyData, mutate: mutateHistory } = useQuizHistory();
  const [stage, setStage] = useState<Stage>("start");
  const [numQuestions, setNumQuestions] = useState(10);
  const [quiz, setQuiz] = useState<Quiz | null>(null);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [answers, setAnswers] = useState<LocalAnswer[]>([]);
  const [result, setResult] = useState<QuizResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (pendingData?.data && stage === "start") {
      const pending = pendingData.data;
      setQuiz(pending);
      const alreadyAnswered = pending.questions?.filter((q) => q.user_answer) ?? [];
      const restored = alreadyAnswered.map((q) => ({
        questionId: q.id,
        questionType: (q.question_type ?? "vocab") as "vocab" | "kanji",
        selected: q.user_answer ?? "",
        correctAnswer: q.correct_answer ?? "",
        displayWord: q.display ?? "",
      }));
      setAnswers(restored);
      setCurrentIndex(alreadyAnswered.length);
      if (alreadyAnswered.length < (pending.questions?.length ?? 0)) {
        setStage("answering");
      }
    }
  }, [pendingData, stage]);

  async function generateQuiz() {
    if (!token) return;
    setLoading(true);
    try {
      const res = await createApiClient(token).quiz.generate(numQuestions);
      if ("error" in res) {
        toast.error(res.error as string);
        return;
      }
      setQuiz(res);
      setCurrentIndex(0);
      setAnswers([]);
      setResult(null);
      setStage("answering");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to generate quiz");
    } finally {
      setLoading(false);
    }
  }

  async function selectChoice(choice: string) {
    if (!token || !quiz?.questions) return;
    const question = quiz.questions[currentIndex];
    if (!question) return;

    const correctAnswer = question.correct_answer ?? "";
    const localAnswer: LocalAnswer = {
      questionId: question.id,
      questionType: (question.question_type ?? "vocab") as "vocab" | "kanji",
      selected: choice,
      correctAnswer,
      displayWord: question.display ?? "",
    };
    const newAnswers = [...answers, localAnswer];
    setAnswers(newAnswers);

    try {
      await createApiClient(token).quiz.answer(
        question.id,
        choice,
        correctAnswer,
      );
    } catch {
      // answer saved locally, backend sync failed — continue anyway
    }

    if (currentIndex + 1 >= quiz.questions.length) {
      setSubmitting(true);
      try {
        const quizResult = await createApiClient(token).quiz.complete(quiz.id);
        setResult(quizResult);
      } catch (err) {
        toast.error(err instanceof Error ? err.message : "Failed to complete quiz");
      }
      setSubmitting(false);
      setStage("results");
      mutateHistory();
    } else {
      setCurrentIndex((i) => i + 1);
    }
  }

  function reset() {
    setStage("start");
    setQuiz(null);
    setCurrentIndex(0);
    setAnswers([]);
    setResult(null);
  }

  const currentQuestion = quiz?.questions?.[currentIndex];
  const choices = currentQuestion?.choices ?? [];

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Quiz</h1>

      {stage === "start" && (
        <>
          <Card className="max-w-md">
            <CardHeader>
              <CardTitle>Start a Quiz</CardTitle>
            </CardHeader>
            <CardContent className="space-y-4">
              <p className="text-sm text-muted-foreground">
                Test yourself on vocabulary and kanji you studied this week.
              </p>
              <div className="flex items-center gap-3">
                <label htmlFor="num" className="text-sm font-medium whitespace-nowrap">
                  Questions:
                </label>
                <select
                  id="num"
                  value={numQuestions}
                  onChange={(e) => setNumQuestions(Number(e.target.value))}
                  className="h-9 rounded-md border border-input bg-transparent px-3 text-sm"
                >
                  {[5, 10, 15, 20].map((n) => (
                    <option key={n} value={n}>{n}</option>
                  ))}
                </select>
              </div>
              <Button onClick={generateQuiz} disabled={loading} className="w-full sm:w-auto">
                {loading ? "Generating..." : "Start Quiz"}
              </Button>
            </CardContent>
          </Card>

          {historyData?.data && historyData.data.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle className="text-lg">Quiz History</CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-2">
                  {historyData.data.map((q) => {
                    const pct = q.total_questions > 0
                      ? Math.round(((q.score ?? 0) / q.total_questions) * 100)
                      : 0;
                    return (
                      <div
                        key={q.id}
                        className="flex items-center justify-between rounded border p-3 text-sm"
                      >
                        <div className="flex flex-col gap-0.5">
                          <span className="font-medium">
                            {new Date(q.completed_at!).toLocaleDateString(undefined, {
                              month: "short",
                              day: "numeric",
                              year: "numeric",
                            })}
                          </span>
                          <span className="text-xs text-muted-foreground">
                            {q.total_questions} questions
                          </span>
                        </div>
                        <div className="flex items-center gap-2">
                          <span className="font-medium">
                            {q.score}/{q.total_questions}
                          </span>
                          <Badge variant={pct >= 70 ? "secondary" : "destructive"}>
                            {pct}%
                          </Badge>
                        </div>
                      </div>
                    );
                  })}
                </div>
              </CardContent>
            </Card>
          )}
        </>
      )}

      {stage === "answering" && currentQuestion && (
        <Card className="max-w-lg w-full">
          <CardHeader>
            <div className="flex items-center justify-between">
              <CardTitle>
                Question {currentIndex + 1} of {quiz?.questions?.length}
              </CardTitle>
              <span className="text-sm text-muted-foreground">
                {answers.length} answered
              </span>
            </div>
            <div className="w-full bg-muted rounded-full h-2 mt-2">
              <div
                className="bg-primary h-2 rounded-full transition-all"
                style={{ width: `${((currentIndex) / (quiz?.questions?.length ?? 1)) * 100}%` }}
              />
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            <div className="text-center py-6">
              <Badge variant="outline" className="mb-3">
                {currentQuestion.question_type === "kanji" ? "Kanji" : "Vocab"}
              </Badge>
              <p className="text-4xl font-bold">
                {currentQuestion.display ?? currentQuestion.vocab?.japanese}
              </p>
            </div>
            <p className="text-center text-sm text-muted-foreground">
              What does this mean in English?
            </p>
            <div className="grid grid-cols-1 gap-2">
              {choices.map((choice) => (
                <Button
                  key={choice}
                  variant="outline"
                  className="h-auto py-3 px-4 text-left justify-start text-sm"
                  onClick={() => selectChoice(choice)}
                >
                  {choice}
                </Button>
              ))}
            </div>
          </CardContent>
        </Card>
      )}

      {stage === "results" && (
        <div className="space-y-4">
          <Card className="max-w-md w-full">
            <CardHeader>
              <CardTitle>Quiz Complete!</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {submitting ? (
                <p className="text-center text-muted-foreground">Calculating results...</p>
              ) : result ? (
                <>
                  <p className="text-5xl font-bold text-center py-4">
                    {result.percentage}%
                  </p>
                  <p className="text-center text-muted-foreground">
                    {result.score} out of {result.total} correct
                  </p>
                </>
              ) : null}
              <Button onClick={reset} className="w-full mt-4">
                Take Another Quiz
              </Button>
            </CardContent>
          </Card>

          <Card className="w-full">
            <CardHeader>
              <CardTitle className="text-lg">Answer Review</CardTitle>
            </CardHeader>
            <CardContent>
              <div className="space-y-2">
                {answers.map((a, i) => {
                  const correct = a.selected.toLowerCase() === a.correctAnswer.toLowerCase();
                  return (
                    <div
                      key={a.questionId}
                      className={`flex flex-col gap-1 rounded p-3 text-sm ${
                        correct ? "bg-green-500/10" : "bg-red-500/10"
                      }`}
                    >
                      <div className="flex items-center justify-between">
                        <div className="flex items-center gap-2">
                          <span className="font-medium">
                            {i + 1}. {a.displayWord}
                          </span>
                          <Badge variant="outline" className="text-xs">
                            {a.questionType === "kanji" ? "漢" : "語"}
                          </Badge>
                        </div>
                        {correct ? (
                          <Badge variant="secondary">Correct</Badge>
                        ) : (
                          <Badge variant="destructive">Wrong</Badge>
                        )}
                      </div>
                      <div className="flex flex-col gap-0.5 text-xs">
                        <span>
                          Your answer: <span className={correct ? "text-green-600 font-medium" : "text-red-600 font-medium"}>{a.selected}</span>
                        </span>
                        {!correct && (
                          <span>
                            Correct answer: <span className="text-green-600 font-medium">{a.correctAnswer}</span>
                          </span>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}

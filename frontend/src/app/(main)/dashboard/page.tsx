"use client";

import Link from "next/link";
import { useProgressStats } from "@/hooks/use-api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

export default function DashboardPage() {
  const { data: vocabStats, error, isLoading, isValidating } = useProgressStats();

  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold">Dashboard</h1>

      <div className={`grid gap-4 grid-cols-2 lg:grid-cols-4 transition-opacity ${isValidating || isLoading ? "opacity-60" : ""}`}>
        <StatsCard title="Vocab Studied" value={vocabStats?.total_studied ?? 0} loading={!vocabStats && isLoading} />
        <StatsCard title="Kanji Studied" value={vocabStats?.kanji_studied ?? 0} loading={!vocabStats && isLoading} />
        <LevelBreakdown title="Vocab by Level" data={vocabStats?.by_level} loading={!vocabStats && isLoading} />
        <LevelBreakdown title="Kanji by Level" data={vocabStats?.kanji_by_level} loading={!vocabStats && isLoading} />
      </div>
      {error && (
        <p className="text-sm text-destructive">Could not load stats: {error.message}</p>
      )}

      <div className="flex gap-3 flex-wrap">
        <Link href="/vocab"><Button>Study Vocabulary</Button></Link>
        <Link href="/kanji"><Button variant="outline">Study Kanji</Button></Link>
        <Link href="/quiz"><Button variant="secondary">Take Quiz</Button></Link>
      </div>
    </div>
  );
}

function StatsCard({ title, value, loading }: { title: string; value: number; loading?: boolean }) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        {loading ? (
          <div className="h-9 w-16 animate-pulse rounded bg-muted" />
        ) : (
          <p className="text-3xl font-bold">{value}</p>
        )}
      </CardContent>
    </Card>
  );
}

function LevelBreakdown({ title, data, loading }: { title: string; data?: Record<string, number>; loading?: boolean }) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        {loading ? (
          <div className="space-y-2">
            <div className="h-4 w-full animate-pulse rounded bg-muted" />
            <div className="h-4 w-3/4 animate-pulse rounded bg-muted" />
          </div>
        ) : data && Object.keys(data).length > 0 ? (
          <div className="space-y-1">
            {Object.entries(data)
              .sort(([a], [b]) => a.localeCompare(b))
              .map(([level, count]) => (
                <div key={level} className="flex justify-between text-sm">
                  <span>{level}</span>
                  <span className="font-medium">{count}</span>
                </div>
              ))}
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">No data yet</p>
        )}
      </CardContent>
    </Card>
  );
}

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

      {error ? (
        <p className="text-destructive">Error loading stats: {error.message}</p>
      ) : !vocabStats && isLoading ? (
        <p className="text-muted-foreground">Loading stats...</p>
      ) : (
        <div className={`grid gap-4 grid-cols-2 lg:grid-cols-4 transition-opacity ${isValidating ? "opacity-60" : ""}`}>
          <StatsCard title="Vocab Studied" value={vocabStats?.total_studied ?? 0} />
          <StatsCard title="Kanji Studied" value={vocabStats?.kanji_studied ?? 0} />
          <LevelBreakdown title="Vocab by Level" data={vocabStats?.by_level} />
          <LevelBreakdown title="Kanji by Level" data={vocabStats?.kanji_by_level} />
        </div>
      )}

      <div className="flex gap-3 flex-wrap">
        <Link href="/vocab"><Button>Study Vocabulary</Button></Link>
        <Link href="/kanji"><Button variant="outline">Study Kanji</Button></Link>
        <Link href="/quiz"><Button variant="secondary">Take Quiz</Button></Link>
      </div>
    </div>
  );
}

function StatsCard({ title, value }: { title: string; value: number }) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        <p className="text-3xl font-bold">{value}</p>
      </CardContent>
    </Card>
  );
}

function LevelBreakdown({ title, data }: { title: string; data?: Record<string, number> }) {
  return (
    <Card>
      <CardHeader className="pb-2">
        <CardTitle className="text-sm font-medium text-muted-foreground">{title}</CardTitle>
      </CardHeader>
      <CardContent>
        {data && Object.keys(data).length > 0 ? (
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

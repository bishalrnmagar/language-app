"use client";

import { useMemo, useState } from "react";
import { useAuth } from "@/hooks/use-auth";
import { useKanjiList, useKanjiProgress } from "@/hooks/use-api";
import { createApiClient } from "@/lib/api";
import { LevelSelector } from "@/components/level-selector";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { toast } from "sonner";

export default function KanjiPage() {
  const { token } = useAuth();
  const [level, setLevel] = useState("N5");
  const [offset, setOffset] = useState(0);
  const limit = 50;

  const { data: kanji, error, isLoading, isValidating } = useKanjiList(level, limit, offset);
  const { data: progress, mutate: mutateProgress } = useKanjiProgress(level);

  const readIds = useMemo(() => {
    const ids = new Set<number>();
    if (progress?.data) {
      for (const p of progress.data) ids.add(p.kanji_id);
    }
    return ids;
  }, [progress]);

  function handleLevelChange(l: string) {
    setLevel(l);
    setOffset(0);
  }

  async function markRead(kanjiId: number) {
    if (!token) return;
    mutateProgress(
      (current) => {
        if (!current) return current;
        return { ...current, data: [...current.data, { kanji_id: kanjiId }] };
      },
      { revalidate: false },
    );
    toast.success("Marked as studied");
    try {
      await createApiClient(token).progress.markKanjiRead(kanjiId);
      mutateProgress();
    } catch (err) {
      mutateProgress();
      toast.error(err instanceof Error ? err.message : "Failed to mark as read");
    }
  }

  const items = kanji?.data ?? [];
  const count = kanji?.count ?? 0;

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <h1 className="text-2xl font-bold">Kanji</h1>
        <LevelSelector value={level} onChange={handleLevelChange} />
      </div>

      {error ? (
        <p className="text-destructive">Error loading kanji: {error.message}</p>
      ) : !kanji && isLoading ? (
        <p className="text-muted-foreground">Loading...</p>
      ) : items.length === 0 && !isValidating ? (
        <p className="text-muted-foreground">No kanji found for {level}.</p>
      ) : (
        <>
          <div className={`grid gap-3 grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 transition-opacity ${isValidating ? "opacity-60" : ""}`}>
            {items.map((item) => (
              <Card key={item.id} className={readIds.has(item.id) ? "border-green-500/50" : ""}>
                <CardHeader className="pb-2 text-center">
                  <div className="flex items-center justify-center gap-2">
                    <CardTitle className="text-4xl">{item.kanji}</CardTitle>
                    {readIds.has(item.id) && <Badge variant="secondary">Studied</Badge>}
                  </div>
                </CardHeader>
                <CardContent className="space-y-1 text-center">
                  <p className="text-sm font-medium">{item.meaning}</p>
                  {item.onyomi && (
                    <p className="text-xs text-muted-foreground">音: {item.onyomi}</p>
                  )}
                  {item.kunyomi && (
                    <p className="text-xs text-muted-foreground">訓: {item.kunyomi}</p>
                  )}
                  {!readIds.has(item.id) && (
                    <Button size="sm" variant="outline" className="mt-2" onClick={() => markRead(item.id)}>
                      Mark as studied
                    </Button>
                  )}
                </CardContent>
              </Card>
            ))}
          </div>

          <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
            <p className="text-sm text-muted-foreground">
              Showing {offset + 1}–{Math.min(offset + limit, count)} of {count}
            </p>
            <div className="flex gap-2">
              <Button
                variant="outline"
                size="sm"
                disabled={offset === 0}
                onClick={() => setOffset((o) => Math.max(0, o - limit))}
              >
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={offset + limit >= count}
                onClick={() => setOffset((o) => o + limit)}
              >
                Next
              </Button>
            </div>
          </div>
        </>
      )}
    </div>
  );
}

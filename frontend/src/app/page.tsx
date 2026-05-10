"use client";

import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/hooks/use-auth";
import { Button } from "@/components/ui/button";
import Link from "next/link";

export default function HomePage() {
  const { user, isLoading } = useAuth();
  const router = useRouter();

  useEffect(() => {
    if (!isLoading && user) {
      router.push("/dashboard");
    }
  }, [user, isLoading, router]);

  if (isLoading || user) {
    return (
      <div className="flex min-h-screen items-center justify-center">
        <div className="h-8 w-8 animate-spin rounded-full border-4 border-muted border-t-primary" />
      </div>
    );
  }

  return (
    <div className="flex min-h-screen flex-col items-center justify-center gap-6 px-4 text-center">
      <h1 className="text-5xl font-bold tracking-tight">日本語</h1>
      <p className="max-w-md text-lg text-muted-foreground">
        Track your JLPT study progress. Vocabulary, kanji, and quizzes — all in one place.
      </p>
      <div className="flex gap-3">
        <Link href="/login"><Button size="lg">Sign in</Button></Link>
        <Link href="/signup"><Button size="lg" variant="outline">Create account</Button></Link>
      </div>
    </div>
  );
}

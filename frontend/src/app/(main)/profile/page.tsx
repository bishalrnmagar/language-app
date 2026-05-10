"use client";

import { useState } from "react";
import { useAuth } from "@/hooks/use-auth";
import { useApi, useProfile, useProgressStats } from "@/hooks/use-api";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { toast } from "sonner";
import type { JLPTLevel } from "@/lib/types";

const LEVELS: JLPTLevel[] = ["N5", "N4", "N3", "N2", "N1"];

export default function ProfilePage() {
  const { user } = useAuth();
  const api = useApi();
  const { data: profile, mutate: mutateProfile } = useProfile();
  const { data: stats } = useProgressStats();
  const [saving, setSaving] = useState(false);
  const [displayName, setDisplayName] = useState<string | null>(null);
  const [preferredLevel, setPreferredLevel] = useState<string | null>(null);

  const currentName = displayName ?? (profile?.display_name as string) ?? "";
  const currentLevel = preferredLevel ?? (profile?.preferred_level as string) ?? "";

  async function handleSave() {
    setSaving(true);
    try {
      await api.auth.updateProfile({
        display_name: currentName || undefined,
        preferred_level: currentLevel || undefined,
      });
      mutateProfile();
      setDisplayName(null);
      setPreferredLevel(null);
      toast.success("Profile updated");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to update profile");
    } finally {
      setSaving(false);
    }
  }

  const hasChanges =
    (displayName !== null && displayName !== ((profile?.display_name as string) ?? "")) ||
    (preferredLevel !== null && preferredLevel !== ((profile?.preferred_level as string) ?? ""));

  return (
    <div className="space-y-6 max-w-2xl">
      <h1 className="text-2xl font-bold">Profile</h1>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Account</CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-2">
            <Label>Email</Label>
            <Input value={user?.email ?? ""} disabled />
          </div>
          <div className="space-y-2">
            <Label htmlFor="displayName">Display Name</Label>
            <Input
              id="displayName"
              value={currentName}
              onChange={(e) => setDisplayName(e.target.value)}
              placeholder="Your name"
            />
          </div>
          <div className="space-y-2">
            <Label htmlFor="level">Preferred JLPT Level</Label>
            <select
              id="level"
              value={currentLevel}
              onChange={(e) => setPreferredLevel(e.target.value)}
              className="h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm"
            >
              <option value="">No preference</option>
              {LEVELS.map((l) => (
                <option key={l} value={l}>{l}</option>
              ))}
            </select>
          </div>
          <Button onClick={handleSave} disabled={saving || !hasChanges}>
            {saving ? "Saving..." : "Save Changes"}
          </Button>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Study Summary</CardTitle>
        </CardHeader>
        <CardContent>
          <div className="grid grid-cols-2 gap-4 text-sm">
            <div>
              <p className="text-muted-foreground">Vocab Studied</p>
              <p className="text-2xl font-bold">{stats?.total_studied ?? 0}</p>
            </div>
            <div>
              <p className="text-muted-foreground">Kanji Studied</p>
              <p className="text-2xl font-bold">{stats?.kanji_studied ?? 0}</p>
            </div>
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Account Info</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-muted-foreground space-y-1">
          <p>User ID: {user?.id}</p>
          <p>Joined: {profile?.created_at ? new Date(profile.created_at as string).toLocaleDateString() : "—"}</p>
        </CardContent>
      </Card>
    </div>
  );
}

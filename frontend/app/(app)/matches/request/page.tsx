"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { matches as matchesApi, players as playersApi } from "@/lib/api";
import { getToken } from "@/lib/auth";
import type { MatchFormat, Team } from "@/types";

const FORMATS: MatchFormat[] = ["5v5", "7v7", "11v11"];

export default function MatchRequestPage() {
  const router = useRouter();
  const [myTeams, setMyTeams] = useState<Team[]>([]);
  const [teamId, setTeamId] = useState<number | null>(null);
  const [format, setFormat] = useState<MatchFormat>("5v5");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [loadingTeams, setLoadingTeams] = useState(true);

  useEffect(() => {
    const token = getToken();
    if (!token) { router.push("/login"); return; }
    playersApi.myTeams(token)
      .then((t) => {
        setMyTeams(t);
        if (t.length === 1) setTeamId(t[0].id);
      })
      .catch(console.error)
      .finally(() => setLoadingTeams(false));
  }, [router]);

  async function handleSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (teamId === null) { setError("Please select a team."); return; }
    setError(null);
    setLoading(true);
    const token = getToken();
    if (!token) { router.push("/login"); return; }

    const form = new FormData(e.currentTarget);
    try {
      await matchesApi.createRequest({
        team_id: teamId,
        format,
        preferred_date: form.get("preferred_date") as string,
        time_start: form.get("time_start") as string,
        time_end: form.get("time_end") as string,
        search_lat: Number(form.get("search_lat")),
        search_lng: Number(form.get("search_lng")),
        search_radius_km: Number(form.get("search_radius_km") || 10),
      }, token);
      router.push("/matches");
    } catch (err: unknown) {
      setError(err instanceof Error ? err.message : "Request failed");
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-md">
      <Card>
        <CardHeader><CardTitle>Request a match</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="flex flex-col gap-4">

            {/* Team selector */}
            <div className="grid gap-1.5">
              <Label>Team</Label>
              {loadingTeams ? (
                <p className="text-sm text-muted-foreground">Loading your teams…</p>
              ) : myTeams.length === 0 ? (
                <p className="text-sm text-destructive">
                  You're not in any team yet. <a href="/teams/new" className="underline">Create one first.</a>
                </p>
              ) : (
                <div className="flex flex-col gap-2">
                  {myTeams.map((t) => (
                    <button
                      key={t.id}
                      type="button"
                      onClick={() => setTeamId(t.id)}
                      className={`flex items-center justify-between rounded-md border px-3 py-2.5 text-sm transition-colors ${
                        teamId === t.id
                          ? "border-primary bg-primary/10 text-foreground"
                          : "border-input hover:bg-accent"
                      }`}
                    >
                      <span className="font-medium">{t.name}</span>
                      <span className="text-xs text-muted-foreground">{t.players.length} player{t.players.length !== 1 ? "s" : ""}</span>
                    </button>
                  ))}
                </div>
              )}
            </div>

            {/* Format */}
            <div className="grid gap-1.5">
              <Label>Format</Label>
              <div className="flex gap-2">
                {FORMATS.map((f) => (
                  <button
                    key={f}
                    type="button"
                    onClick={() => setFormat(f)}
                    className={`flex-1 rounded-md border px-3 py-2 text-sm font-medium transition-colors ${
                      format === f
                        ? "border-primary bg-primary text-primary-foreground"
                        : "border-input hover:bg-accent"
                    }`}
                  >
                    {f}
                  </button>
                ))}
              </div>
            </div>

            <div className="grid gap-1.5">
              <Label htmlFor="preferred_date">Date</Label>
              <Input id="preferred_date" name="preferred_date" type="date" required />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="grid gap-1.5">
                <Label htmlFor="time_start">From</Label>
                <Input id="time_start" name="time_start" type="time" required />
              </div>
              <div className="grid gap-1.5">
                <Label htmlFor="time_end">To</Label>
                <Input id="time_end" name="time_end" type="time" required />
              </div>
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div className="grid gap-1.5">
                <Label htmlFor="search_lat">Latitude</Label>
                <Input id="search_lat" name="search_lat" type="number" step="any" required placeholder="51.5" />
              </div>
              <div className="grid gap-1.5">
                <Label htmlFor="search_lng">Longitude</Label>
                <Input id="search_lng" name="search_lng" type="number" step="any" required placeholder="-0.1" />
              </div>
            </div>

            <div className="grid gap-1.5">
              <Label htmlFor="search_radius_km">Search radius (km)</Label>
              <Input id="search_radius_km" name="search_radius_km" type="number" defaultValue={10} />
            </div>

            {error && <p className="text-sm text-destructive">{error}</p>}
            <Button type="submit" disabled={loading || myTeams.length === 0 || teamId === null}>
              {loading ? "Submitting…" : "Submit request"}
            </Button>
          </form>
        </CardContent>
      </Card>
    </div>
  );
}

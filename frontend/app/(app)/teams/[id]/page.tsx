"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { teams, players as playersApi } from "@/lib/api";
import { getToken } from "@/lib/auth";
import { getMockRoster } from "@/lib/mock-data";
import type { Player, Team } from "@/types";

const POSITION_COLOR: Record<string, string> = {
  GK:  "bg-yellow-500/15 text-yellow-400 border-yellow-500/30",
  DEF: "bg-blue-500/15  text-blue-400  border-blue-500/30",
  MID: "bg-green-500/15 text-green-400 border-green-500/30",
  FWD: "bg-red-500/15   text-red-400   border-red-500/30",
};

export default function TeamPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [team, setTeam] = useState<Team | null>(null);
  const [currentPlayer, setCurrentPlayer] = useState<Player | null>(null);

  useEffect(() => {
    teams.get(Number(id)).then(setTeam).catch(() => router.push("/teams"));
    const token = getToken();
    if (token) playersApi.me(token).then(setCurrentPlayer).catch(console.error);
  }, [id, router]);

  if (!team) return <p className="text-muted-foreground">Loading…</p>;

  const isCaptain = currentPlayer?.id === team.captain_id;
  const roster = getMockRoster(team.id);
  const avgElo = Math.round(roster.reduce((sum, p) => sum + p.elo_rating, 0) / roster.length);

  return (
    <div className="flex flex-col gap-6 max-w-2xl mx-auto">

      {/* Header */}
      <div className="flex items-center gap-4">
        <div className="w-16 h-16 rounded-2xl overflow-hidden shrink-0 bg-zinc-800 border border-zinc-700">
          <img
            src={`https://api.dicebear.com/9.x/shapes/svg?seed=${encodeURIComponent(team.name)}`}
            alt={team.name}
            className="w-full h-full object-cover"
          />
        </div>
        <div className="flex-1 min-w-0">
          <h1 className="text-2xl font-bold truncate">{team.name}</h1>
          <p className="text-xs text-muted-foreground mt-0.5">
            {roster.length} players
            <span className="mx-1.5 opacity-40">·</span>
            <span className="font-semibold text-foreground tabular-nums">{avgElo}</span>
            <span className="ml-1 opacity-60">avg ELO</span>
          </p>
        </div>
        {isCaptain && (
          <Button asChild className="shrink-0">
            <Link href={`/matches/find?team_id=${team.id}`}>▶ Find Match</Link>
          </Button>
        )}
      </div>

      {/* Roster */}
      <Card>
        <CardHeader><CardTitle className="text-base">Roster</CardTitle></CardHeader>
        <CardContent className="flex flex-col divide-y divide-border px-2">
          {roster.map((p, index) => (
            <Link
              key={p.id}
              href={`/players/${p.id}`}
              className="flex items-center gap-3 py-2.5 px-2 -mx-2 rounded-md hover:bg-accent/50 transition-colors"
            >
              <Avatar className="h-8 w-8 shrink-0">
                <AvatarFallback className="text-xs">
                  {p.name.split(" ").map((w) => w[0]).join("").slice(0, 2).toUpperCase()}
                </AvatarFallback>
              </Avatar>

              <div className="flex-1 min-w-0">
                <p className="text-sm font-medium truncate">
                  {p.name}
                  {index === 0 && (
                    <span className="ml-1.5 text-[10px] font-bold text-amber-400 uppercase tracking-wide">C</span>
                  )}
                </p>
              </div>

              <Badge variant="outline" className={`text-xs shrink-0 ${POSITION_COLOR[p.position] ?? ""}`}>
                {p.position}
              </Badge>
              <span className="text-sm font-semibold tabular-nums text-muted-foreground shrink-0 w-10 text-right">
                {Math.round(p.elo_rating)}
              </span>
            </Link>
          ))}
        </CardContent>
      </Card>

    </div>
  );
}

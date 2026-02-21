"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { Input } from "@/components/ui/input";
import { teams, players as playersApi } from "@/lib/api";
import { getToken } from "@/lib/auth";
import type { Player, Team } from "@/types";

export default function TeamPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const [team, setTeam] = useState<Team | null>(null);
  const [currentPlayer, setCurrentPlayer] = useState<Player | null>(null);
  const [invitePlayerId, setInvitePlayerId] = useState("");
  const [inviteMsg, setInviteMsg] = useState<string | null>(null);

  useEffect(() => {
    teams.get(Number(id)).then(setTeam).catch(() => router.push("/teams"));
    const token = getToken();
    if (token) playersApi.me(token).then(setCurrentPlayer).catch(console.error);
  }, [id, router]);

  async function handleInvite(e: React.FormEvent) {
    e.preventDefault();
    const token = getToken();
    if (!token || !team) return;
    try {
      await teams.invite(team.id, Number(invitePlayerId), token);
      setInviteMsg("Invite sent!");
      setInvitePlayerId("");
    } catch (err: unknown) {
      setInviteMsg(err instanceof Error ? err.message : "Failed to send invite");
    }
  }

  if (!team) return <p className="text-muted-foreground">Loading…</p>;

  const isCaptain = currentPlayer?.id === team.captain_id;

  return (
    <div className="flex flex-col gap-6 max-w-2xl">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold">{team.name}</h1>
          <p className="text-xs text-muted-foreground mt-0.5">{team.players.length} players</p>
        </div>
        {isCaptain && (
          <Button asChild>
            <Link href={`/matches/find?team_id=${team.id}`}>▶ Find Match</Link>
          </Button>
        )}
      </div>

      {/* Roster */}
      <Card>
        <CardHeader><CardTitle className="text-base">Roster</CardTitle></CardHeader>
        <CardContent className="flex flex-col gap-3">
          {team.players.map((p) => (
            <div key={p.id} className="flex items-center gap-3">
              <Avatar className="h-8 w-8">
                <AvatarFallback className="text-xs">{p.name[0]}</AvatarFallback>
              </Avatar>
              <div className="flex-1">
                <p className="text-sm font-medium">{p.name}</p>
              </div>
              <Badge variant="outline" className="text-xs">{p.position}</Badge>
              <span className="text-xs text-muted-foreground">{Math.round(p.elo_rating)}</span>
            </div>
          ))}
        </CardContent>
      </Card>

      {/* Invite player */}
      <Card>
        <CardHeader><CardTitle className="text-base">Invite a player</CardTitle></CardHeader>
        <CardContent>
          <form onSubmit={handleInvite} className="flex gap-2">
            <Input
              placeholder="Player ID"
              value={invitePlayerId}
              onChange={(e) => setInvitePlayerId(e.target.value)}
              className="max-w-[160px]"
              type="number"
            />
            <Button type="submit" size="sm">Send invite</Button>
          </form>
          {inviteMsg && <p className="mt-2 text-sm text-muted-foreground">{inviteMsg}</p>}
        </CardContent>
      </Card>
    </div>
  );
}

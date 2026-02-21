"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { players as playersApi, matches as matchesApi } from "@/lib/api";
import { getToken } from "@/lib/auth";
import type { Invite, Match, Player } from "@/types";

export default function DashboardPage() {
  const router = useRouter();
  const [player, setPlayer] = useState<Player | null>(null);
  const [pendingInvites, setPendingInvites] = useState<Invite[]>([]);
  const [myMatches, setMyMatches] = useState<Match[]>([]);

  useEffect(() => {
    const token = getToken();
    if (!token) { router.push("/login"); return; }

    Promise.all([
      playersApi.me(token),
      playersApi.myInvites(token),
      matchesApi.myMatches(token),
    ]).then(([p, invites, m]) => {
      setPlayer(p);
      setPendingInvites(invites);
      setMyMatches(m);
    }).catch(() => router.push("/login"));
  }, [router]);

  if (!player) return <p className="text-muted-foreground">Loading…</p>;

  return (
    <div className="grid gap-6 md:grid-cols-3">
      {/* Player card */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">My Profile</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-2">
          <p className="text-2xl font-bold">{player.name}</p>
          <div className="flex gap-2">
            <Badge variant="secondary">{player.position}</Badge>
            <Badge variant="outline">ELO {Math.round(player.elo_rating)}</Badge>
          </div>
        </CardContent>
      </Card>

      {/* Pending invites */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Pending Invites</CardTitle>
        </CardHeader>
        <CardContent>
          {pendingInvites.length === 0 ? (
            <p className="text-sm text-muted-foreground">No pending invites</p>
          ) : (
            <ul className="flex flex-col gap-2">
              {pendingInvites.map((inv) => (
                <li key={inv.id} className="text-sm">
                  Team #{inv.team_id}
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      {/* Upcoming matches */}
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Upcoming Matches</CardTitle>
        </CardHeader>
        <CardContent>
          {myMatches.filter((m) => m.status === "SCHEDULED").length === 0 ? (
            <p className="text-sm text-muted-foreground">No upcoming matches</p>
          ) : (
            <ul className="flex flex-col gap-2">
              {myMatches
                .filter((m) => m.status === "SCHEDULED")
                .map((m) => (
                  <li key={m.id} className="text-sm">
                    {m.scheduled_date} · {m.scheduled_time.slice(0, 5)}
                  </li>
                ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

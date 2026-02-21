"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Badge } from "@/components/ui/badge";
import { matches as matchesApi, players as playersApi } from "@/lib/api";
import { getToken } from "@/lib/auth";
import type { Match, MatchRequest, Team } from "@/types";

const STATUS_VARIANT: Record<string, "default" | "secondary" | "destructive" | "outline"> = {
  PROPOSED:  "outline",
  SCHEDULED: "default",
  PLAYED:    "secondary",
  CANCELLED: "destructive",
};

function fmtDate(iso: string) {
  return new Date(iso + "T00:00:00").toLocaleDateString("en-GB", {
    weekday: "short", day: "numeric", month: "short",
  });
}

export default function MatchesPage() {
  const router = useRouter();
  const [myMatches, setMyMatches] = useState<Match[]>([]);
  const [myRequests, setMyRequests] = useState<MatchRequest[]>([]);
  const [myTeams, setMyTeams] = useState<Team[]>([]);

  useEffect(() => {
    const token = getToken();
    if (!token) { router.push("/login"); return; }
    Promise.all([
      matchesApi.myMatches(token),
      matchesApi.myRequests(token),
      playersApi.myTeams(token),
    ]).then(([m, reqs, teams]) => {
      setMyMatches(m);
      setMyRequests(reqs);
      setMyTeams(teams);
    }).catch(console.error);
  }, [router]);

  const teamName = (id: number) => myTeams.find((t) => t.id === id)?.name ?? `Team #${id}`;

  const proposed = myMatches.filter((m) => m.status === "PROPOSED");
  const others = myMatches.filter((m) => m.status !== "PROPOSED");
  const awaitingSquad = myRequests.filter((r) => r.status === "AWAITING_SQUAD");
  const openRequests = myRequests.filter((r) => r.status === "OPEN");

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Matches</h1>
        <Button asChild>
          <Link href="/matches/request">Request a match</Link>
        </Button>
      </div>

      {/* Proposed matches — action required */}
      {proposed.length > 0 && (
        <section className="flex flex-col gap-3">
          <h2 className="text-sm font-semibold uppercase tracking-widest text-muted-foreground">Action required</h2>
          {proposed.map((m) => (
            <Link key={m.id} href={`/matches/${m.id}`}>
              <Card className="border-primary/50 hover:bg-accent transition-colors cursor-pointer">
                <CardContent className="flex items-center justify-between py-4">
                  <div className="flex flex-col gap-0.5">
                    <p className="text-sm font-semibold">
                      {teamName(m.team_a_id)} <span className="text-muted-foreground font-normal">vs</span> {teamName(m.team_b_id)}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {fmtDate(m.scheduled_date)} · {m.scheduled_time.slice(0, 5)}
                    </p>
                  </div>
                  <div className="flex items-center gap-2">
                    <Badge variant="outline">Match Found</Badge>
                    <span className="text-xs text-primary font-medium">Review →</span>
                  </div>
                </CardContent>
              </Card>
            </Link>
          ))}
        </section>
      )}

      {/* Pending squad confirmations */}
      {awaitingSquad.length > 0 && (
        <section className="flex flex-col gap-3">
          <h2 className="text-sm font-semibold uppercase tracking-widest text-muted-foreground">Awaiting squad</h2>
          {awaitingSquad.map((r) => (
            <Card key={r.id}>
              <CardContent className="flex items-center justify-between py-4">
                <div className="flex flex-col gap-0.5">
                  <p className="text-sm font-medium">{teamName(r.team_id)} · {r.format}</p>
                  <p className="text-xs text-muted-foreground">{fmtDate(r.preferred_date)}</p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="outline">Awaiting squad</Badge>
                  <Button size="sm" variant="default" asChild>
                    <Link href={`/matches/requests/${r.id}/squad`}>Confirm</Link>
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </section>
      )}

      {/* Open requests in matchmaking pool */}
      {openRequests.length > 0 && (
        <p className="text-sm text-muted-foreground">
          {openRequests.length} open request{openRequests.length > 1 ? "s" : ""} in the matchmaking pool.
        </p>
      )}

      {/* Scheduled / played matches */}
      {others.length > 0 && (
        <section className="flex flex-col gap-3">
          {proposed.length > 0 && (
            <h2 className="text-sm font-semibold uppercase tracking-widest text-muted-foreground">All matches</h2>
          )}
          {others.map((m) => (
            <Link key={m.id} href={`/matches/${m.id}`}>
              <Card className="hover:bg-accent transition-colors cursor-pointer">
                <CardContent className="flex items-center justify-between py-4">
                  <div className="flex flex-col gap-0.5">
                    <p className="text-sm font-medium">
                      {teamName(m.team_a_id)} <span className="text-muted-foreground">vs</span> {teamName(m.team_b_id)}
                    </p>
                    <p className="text-xs text-muted-foreground">
                      {fmtDate(m.scheduled_date)} · {m.scheduled_time.slice(0, 5)}
                      {m.status === "PLAYED" && m.score_a !== null && ` · ${m.score_a}–${m.score_b}`}
                    </p>
                  </div>
                  <Badge variant={STATUS_VARIANT[m.status] ?? "outline"}>{m.status}</Badge>
                </CardContent>
              </Card>
            </Link>
          ))}
        </section>
      )}

      {myMatches.length === 0 && myRequests.length === 0 && (
        <p className="text-muted-foreground">No matches yet.</p>
      )}
    </div>
  );
}

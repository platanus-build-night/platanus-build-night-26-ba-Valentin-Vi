"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { teams as teamsApi, invites as invitesApi, players as playersApi } from "@/lib/api";
import { getToken } from "@/lib/auth";
import type { Invite, TeamLeaderboard } from "@/types";

// ── Rank config ───────────────────────────────────────────────────────────────

type RankConfig = {
  rowClass: string;
  badgeClass: string;
  avatarClass: string;
  rankLabel: string | null;
  rankLabelClass: string;
};

function getRank(rank: number): RankConfig {
  if (rank === 1) return {
    rowClass: "border-l-4 border-l-cyan-400 bg-cyan-400/5",
    badgeClass: "bg-cyan-400/15 text-cyan-300 border border-cyan-400/40 font-bold",
    avatarClass: "bg-cyan-500 text-white",
    rankLabel: "◆ Diamond",
    rankLabelClass: "text-cyan-400",
  };
  if (rank === 2) return {
    rowClass: "border-l-4 border-l-red-500 bg-red-500/5",
    badgeClass: "bg-red-500/15 text-red-400 border border-red-500/40 font-bold",
    avatarClass: "bg-red-500 text-white",
    rankLabel: null,
    rankLabelClass: "",
  };
  if (rank === 3) return {
    rowClass: "border-l-4 border-l-amber-500 bg-amber-500/5",
    badgeClass: "bg-amber-500/15 text-amber-400 border border-amber-500/40 font-bold",
    avatarClass: "bg-amber-500 text-white",
    rankLabel: "Bronze",
    rankLabelClass: "text-amber-500",
  };
  return {
    rowClass: "",
    badgeClass: "bg-zinc-800 text-zinc-500 border border-zinc-700",
    avatarClass: "bg-zinc-700 text-zinc-300",
    rankLabel: null,
    rankLabelClass: "",
  };
}

function initials(name: string): string {
  const words = name.trim().split(/\s+/);
  if (words.length >= 2) return (words[0][0] + words[1][0]).toUpperCase();
  return name.slice(0, 2).toUpperCase();
}

// ── Leaderboard row ───────────────────────────────────────────────────────────

function LeaderboardRow({ team, rank }: { team: TeamLeaderboard; rank: number }) {
  const cfg = getRank(rank);

  return (
    <Link href={`/teams/${team.id}`}>
      <div className={`flex items-center gap-4 px-4 py-3 rounded-lg hover:bg-accent/60 transition-colors cursor-pointer ${cfg.rowClass}`}>

        {/* Rank badge */}
        <div className="flex flex-col items-center w-10 shrink-0">
          <span className={`text-sm w-8 h-8 flex items-center justify-center rounded-md ${cfg.badgeClass}`}>
            {rank}
          </span>
          {cfg.rankLabel && (
            <span className={`text-[10px] font-semibold mt-0.5 ${cfg.rankLabelClass}`}>
              {cfg.rankLabel}
            </span>
          )}
        </div>

        {/* Team logo */}
        <div className="w-10 h-10 rounded-full overflow-hidden shrink-0 bg-zinc-800 border border-zinc-700">
          <img
            src={`https://api.dicebear.com/9.x/shapes/svg?seed=${encodeURIComponent(team.name)}`}
            alt={team.name}
            className="w-full h-full object-cover"
          />
        </div>

        {/* Name */}
        <div className="flex-1 min-w-0">
          <p className="font-semibold text-sm truncate">{team.name}</p>
          <p className="text-xs text-muted-foreground">
            {team.player_count} {team.player_count === 1 ? "player" : "players"}
          </p>
        </div>

        {/* ELO */}
        <div className="text-right shrink-0">
          <p className={`text-lg font-bold tabular-nums ${rank === 1 ? "text-cyan-300" : rank === 2 ? "text-red-400" : rank === 3 ? "text-amber-400" : "text-foreground"}`}>
            {Math.round(team.avg_elo)}
          </p>
          <p className="text-[10px] text-muted-foreground uppercase tracking-wide">ELO</p>
        </div>
      </div>
    </Link>
  );
}

// ── Page ──────────────────────────────────────────────────────────────────────

export default function TeamsPage() {
  const router = useRouter();
  const [leaderboard, setLeaderboard] = useState<TeamLeaderboard[]>([]);
  const [invites, setInvites] = useState<Invite[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = getToken();
    if (!token) { router.push("/login"); return; }

    Promise.all([
      teamsApi.leaderboard(15),
      playersApi.myInvites(token),
    ])
      .then(([lb, inv]) => { setLeaderboard(lb); setInvites(inv); })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [router]);

  async function respondInvite(inviteId: number, action: "accept" | "decline") {
    const token = getToken()!;
    const fn = action === "accept" ? invitesApi.accept : invitesApi.decline;
    const updated = await fn(inviteId, token);
    setInvites((prev) => prev.filter((i) => i.id !== updated.id));
  }

  return (
    <div className="flex flex-col gap-6 max-w-2xl mx-auto">

      {/* Header */}
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Teams</h1>
        <Button asChild size="sm">
          <Link href="/teams/new">+ Create team</Link>
        </Button>
      </div>

      {/* Pending invites */}
      {invites.length > 0 && (
        <section className="flex flex-col gap-2">
          <h2 className="text-xs font-semibold uppercase tracking-widest text-muted-foreground">
            Pending invites
          </h2>
          {invites.map((inv) => (
            <Card key={inv.id}>
              <CardContent className="flex items-center justify-between py-3 px-4">
                <span className="text-sm">
                  Invited to <Link href={`/teams/${inv.team_id}`} className="font-semibold hover:underline">Team #{inv.team_id}</Link>
                </span>
                <div className="flex gap-2">
                  <Button size="sm" onClick={() => respondInvite(inv.id, "accept")}>Accept</Button>
                  <Button size="sm" variant="outline" onClick={() => respondInvite(inv.id, "decline")}>Decline</Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </section>
      )}

      {/* Leaderboard */}
      <section className="flex flex-col gap-1">
        <div className="flex items-center justify-between mb-2">
          <h2 className="text-xs font-semibold uppercase tracking-widest text-muted-foreground">
            Leaderboard
          </h2>
          <span className="text-xs text-muted-foreground">Top 15 by ELO</span>
        </div>

        {loading ? (
          <p className="text-sm text-muted-foreground py-4 text-center">Loading…</p>
        ) : leaderboard.length === 0 ? (
          <p className="text-sm text-muted-foreground py-4 text-center">No teams yet.</p>
        ) : (
          <div className="flex flex-col divide-y divide-border rounded-xl border overflow-hidden">
            {leaderboard.map((team, i) => (
              <LeaderboardRow key={team.id} team={team} rank={i + 1} />
            ))}
          </div>
        )}
      </section>

    </div>
  );
}

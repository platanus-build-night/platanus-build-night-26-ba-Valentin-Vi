"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Badge } from "@/components/ui/badge";
import { matches as matchesApi, players as playersApi } from "@/lib/api";
import { getToken } from "@/lib/auth";
import type { MatchDetail, Player } from "@/types";

// ── Pitch ─────────────────────────────────────────────────────────────────────

type Pos = "GK" | "DEF" | "MID" | "FWD";
const TEAM_A_Y: Record<Pos, number> = { GK: 65, DEF: 150, MID: 232, FWD: 272 };
const TEAM_B_Y: Record<Pos, number> = { GK: 515, DEF: 430, MID: 348, FWD: 308 };

function spreadX(count: number): number[] {
  if (count === 0) return [];
  if (count === 1) return [200];
  const span = Math.min(260, count * 68);
  const start = 200 - span / 2;
  return Array.from({ length: count }, (_, i) => start + (span / (count - 1)) * i);
}

function PitchTeam({
  players,
  posY,
  fill,
}: {
  players: Player[];
  posY: Record<Pos, number>;
  fill: string;
}) {
  const groups: Record<Pos, Player[]> = { GK: [], DEF: [], MID: [], FWD: [] };
  players.forEach((p) => {
    if (p.position in groups) groups[p.position as Pos].push(p);
  });

  return (
    <>
      {(Object.entries(groups) as [Pos, Player[]][]).flatMap(([pos, group]) => {
        const xs = spreadX(group.length);
        const y = posY[pos];
        return group.map((player, i) => (
          <g key={player.id} transform={`translate(${xs[i]},${y})`}>
            <circle r={15} fill={fill} opacity={0.92} />
            <text textAnchor="middle" dy="0.35em" fontSize="8.5" fontWeight="700" fill="white">
              {pos}
            </text>
          </g>
        ));
      })}
    </>
  );
}

function FootballPitch({ detail }: { detail: MatchDetail }) {
  return (
    <svg viewBox="0 0 400 580" className="w-full mx-auto" style={{ maxHeight: 320 }} aria-label="Football pitch">
      <rect width="400" height="580" fill="#166534" />
      {Array.from({ length: 8 }, (_, i) => (
        <rect key={i} x="20" y={20 + i * 67.5} width="360" height="67.5"
          fill={i % 2 === 0 ? "#15803d" : "#166534"} />
      ))}
      <rect x="20" y="20" width="360" height="540" fill="none" stroke="white" strokeWidth="2" opacity="0.75" />
      <line x1="20" y1="290" x2="380" y2="290" stroke="white" strokeWidth="1.5" opacity="0.75" />
      <circle cx="200" cy="290" r="50" fill="none" stroke="white" strokeWidth="1.5" opacity="0.75" />
      <circle cx="200" cy="290" r="3" fill="white" opacity="0.75" />
      <rect x="90" y="20" width="220" height="92" fill="none" stroke="white" strokeWidth="1.5" opacity="0.75" />
      <circle cx="200" cy="130" r="3" fill="white" opacity="0.75" />
      <rect x="90" y="448" width="220" height="92" fill="none" stroke="white" strokeWidth="1.5" opacity="0.75" />
      <circle cx="200" cy="450" r="3" fill="white" opacity="0.75" />
      <PitchTeam players={detail.team_a.players} posY={TEAM_A_Y} fill="#3b82f6" />
      <PitchTeam players={detail.team_b.players} posY={TEAM_B_Y} fill="#ef4444" />
    </svg>
  );
}

// ── Helpers ───────────────────────────────────────────────────────────────────

function avgElo(players: { elo_rating: number }[]): number {
  if (!players.length) return 1000;
  return Math.round(players.reduce((s, p) => s + p.elo_rating, 0) / players.length);
}

function fmtDate(iso: string) {
  return new Date(iso + "T00:00:00").toLocaleDateString("en-GB", {
    weekday: "short", day: "numeric", month: "short",
  });
}

const STATUS_VARIANT: Record<string, "default" | "secondary" | "destructive" | "outline"> = {
  PROPOSED:  "outline",
  SCHEDULED: "default",
  PLAYED:    "secondary",
  CANCELLED: "destructive",
};

// ── Page ──────────────────────────────────────────────────────────────────────

export default function MatchPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();

  const [detail, setDetail] = useState<MatchDetail | null>(null);
  const [me, setMe] = useState<Player | null>(null);
  const [loading, setLoading] = useState(true);
  const [acting, setActing] = useState<"accept" | "decline" | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const token = getToken();
    Promise.all([
      matchesApi.get(Number(id)),
      token ? playersApi.me(token) : Promise.resolve(null),
    ])
      .then(([m, p]) => { setDetail(m); setMe(p); })
      .catch(() => setError("Match not found."))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading) {
    return <div className="flex items-center justify-center min-h-[62vh]"><p className="text-muted-foreground text-sm">Loading…</p></div>;
  }
  if (error || !detail) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[62vh] gap-4 text-center">
        <p className="text-muted-foreground">{error ?? "Something went wrong."}</p>
        <Button variant="outline" asChild><Link href="/matches">Back to matches</Link></Button>
      </div>
    );
  }

  const eloA = avgElo(detail.team_a.players);
  const eloB = avgElo(detail.team_b.players);
  const eloDiff = eloA - eloB;
  const isCaptain = me && (me.id === detail.team_a.captain_id || me.id === detail.team_b.captain_id);
  const isProposed = detail.status === "PROPOSED";

  async function handleAccept() {
    const token = getToken();
    if (!token) { router.push("/login"); return; }
    setActing("accept");
    setError(null);
    try {
      await matchesApi.accept(detail!.id, token);
      router.push("/matches");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to accept");
      setActing(null);
    }
  }

  async function handleDecline() {
    const token = getToken();
    if (!token) { router.push("/login"); return; }
    setActing("decline");
    setError(null);
    try {
      await matchesApi.decline(detail!.id, token);
      router.push("/matches");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to decline");
      setActing(null);
    }
  }

  return (
    <div className="flex flex-col gap-6 max-w-lg mx-auto pb-8">
      {/* Back + status */}
      <div className="flex items-center justify-between">
        <Link href="/matches" className="text-sm text-muted-foreground hover:text-foreground">← Matches</Link>
        <Badge variant={STATUS_VARIANT[detail.status] ?? "outline"}>{detail.status}</Badge>
      </div>

      {/* Heading */}
      <div className="text-center">
        {isProposed && (
          <p className="text-xs font-medium uppercase tracking-widest text-muted-foreground mb-1">Match Found</p>
        )}
        <h1 className="text-2xl font-bold">
          {detail.team_a.name} <span className="text-muted-foreground font-normal">vs</span> {detail.team_b.name}
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          {fmtDate(detail.scheduled_date)} · {detail.scheduled_time.slice(0, 5)}
        </p>
      </div>

      {/* ELO comparison */}
      <div className="grid grid-cols-3 items-center text-center rounded-xl border bg-card p-5">
        <div>
          <p className="text-xs text-muted-foreground mb-1 truncate">{detail.team_a.name}</p>
          <p className="text-3xl font-bold text-blue-500">{eloA}</p>
          <p className="text-xs text-muted-foreground">avg ELO</p>
        </div>
        <div className="flex flex-col items-center gap-1">
          <p className="text-lg font-bold text-muted-foreground">vs</p>
          {eloDiff !== 0 && (
            <span className={`text-xs font-medium ${eloDiff > 0 ? "text-green-500" : "text-red-500"}`}>
              {eloDiff > 0 ? `+${eloDiff}` : eloDiff} ELO
            </span>
          )}
        </div>
        <div>
          <p className="text-xs text-muted-foreground mb-1 truncate">{detail.team_b.name}</p>
          <p className="text-3xl font-bold text-red-500">{eloB}</p>
          <p className="text-xs text-muted-foreground">avg ELO</p>
        </div>
      </div>

      {/* Pitch */}
      <FootballPitch detail={detail} />

      {/* Rosters */}
      <div className="grid grid-cols-2 gap-6 text-sm">
        <div>
          <p className="font-semibold text-blue-500 mb-2">{detail.team_a.name}</p>
          <div className="flex flex-col gap-1">
            {detail.team_a.players.map((p) => (
              <div key={p.id} className="flex items-center gap-2">
                <span className="text-xs text-muted-foreground w-7 shrink-0">{p.position}</span>
                <span className="truncate">{p.name}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="text-right">
          <p className="font-semibold text-red-500 mb-2">{detail.team_b.name}</p>
          <div className="flex flex-col gap-1">
            {detail.team_b.players.map((p) => (
              <div key={p.id} className="flex items-center justify-end gap-2">
                <span className="truncate">{p.name}</span>
                <span className="text-xs text-muted-foreground w-7 shrink-0">{p.position}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Played score */}
      {detail.status === "PLAYED" && detail.score_a !== null && detail.score_b !== null && (
        <div className="rounded-xl border bg-card p-4 text-center">
          <p className="text-xs uppercase tracking-widest text-muted-foreground mb-1">Final Score</p>
          <p className="text-4xl font-bold tabular-nums">
            {detail.score_a} <span className="text-muted-foreground text-2xl">–</span> {detail.score_b}
          </p>
        </div>
      )}

      {/* Actions */}
      {error && <p className="text-sm text-destructive text-center">{error}</p>}

      {isProposed && isCaptain && (
        <div className="flex gap-3">
          <Button variant="outline" className="flex-1" onClick={handleDecline} disabled={acting !== null}>
            {acting === "decline" ? "Declining…" : "Decline"}
          </Button>
          <Button className="flex-1" onClick={handleAccept} disabled={acting !== null}>
            {acting === "accept" ? "Accepting…" : "Accept Match"}
          </Button>
        </div>
      )}

      {isProposed && !isCaptain && (
        <p className="text-sm text-muted-foreground text-center">Waiting for the captain to respond.</p>
      )}
    </div>
  );
}

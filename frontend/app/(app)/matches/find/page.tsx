"use client";

import { Suspense, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { ApiError, matches as matchesApi, players as playersApi, teams as teamsApi } from "@/lib/api";
import { getToken } from "@/lib/auth";
import type { Match, MatchFormat, Player, Team } from "@/types";

// ── Constants ─────────────────────────────────────────────────────────────────

const FORMATS: MatchFormat[] = ["5v5", "7v7", "11v11"];

type ViewState = "filters" | "loading" | "result" | "no_match";
type Pos = "GK" | "DEF" | "MID" | "FWD";

const TEAM_A_Y: Record<Pos, number> = { GK: 65, DEF: 150, MID: 232, FWD: 272 };
const TEAM_B_Y: Record<Pos, number> = { GK: 515, DEF: 430, MID: 348, FWD: 308 };

// ── Helpers ───────────────────────────────────────────────────────────────────

function avgElo(players: Player[]): number {
  if (!players.length) return 1000;
  return Math.round(players.reduce((s, p) => s + p.elo_rating, 0) / players.length);
}

function spreadX(count: number): number[] {
  if (count === 0) return [];
  if (count === 1) return [200];
  const span = Math.min(260, count * 68);
  const start = 200 - span / 2;
  return Array.from({ length: count }, (_, i) => start + (span / (count - 1)) * i);
}

// ── Football Pitch SVG ────────────────────────────────────────────────────────

function FootballPitch({ teamA, teamB }: { teamA: Player[]; teamB: Player[] }) {
  function renderTeam(players: Player[], posY: Record<Pos, number>, fill: string) {
    const groups: Record<Pos, Player[]> = { GK: [], DEF: [], MID: [], FWD: [] };
    players.forEach((p) => {
      if (p.position in groups) groups[p.position as Pos].push(p);
    });

    return Object.entries(groups).flatMap(([pos, group]) => {
      const xs = spreadX(group.length);
      const y = posY[pos as Pos];
      return group.map((player, i) => (
        <g key={player.id} transform={`translate(${xs[i]},${y})`}>
          <circle r={15} fill={fill} opacity={0.92} />
          <text
            textAnchor="middle"
            dy="0.35em"
            fontSize="8.5"
            fontWeight="700"
            fill="white"
            letterSpacing="0.5"
          >
            {pos}
          </text>
        </g>
      ));
    });
  }

  return (
    <svg
      viewBox="0 0 400 580"
      className="w-full mx-auto"
      style={{ maxHeight: 320 }}
      aria-label="Football pitch"
    >
      {/* Background */}
      <rect width="400" height="580" fill="#166534" />

      {/* Alternating stripes */}
      {Array.from({ length: 8 }, (_, i) => (
        <rect
          key={i}
          x="20" y={20 + i * 67.5}
          width="360" height="67.5"
          fill={i % 2 === 0 ? "#15803d" : "#166534"}
        />
      ))}

      {/* Pitch border */}
      <rect x="20" y="20" width="360" height="540" fill="none" stroke="white" strokeWidth="2" opacity="0.75" />

      {/* Center line */}
      <line x1="20" y1="290" x2="380" y2="290" stroke="white" strokeWidth="1.5" opacity="0.75" />

      {/* Center circle + spot */}
      <circle cx="200" cy="290" r="50" fill="none" stroke="white" strokeWidth="1.5" opacity="0.75" />
      <circle cx="200" cy="290" r="3" fill="white" opacity="0.75" />

      {/* Top goal */}
      <rect x="152" y="8" width="96" height="14" fill="none" stroke="white" strokeWidth="1.5" opacity="0.75" />
      {/* Top goal area */}
      <rect x="133" y="20" width="134" height="38" fill="none" stroke="white" strokeWidth="1.5" opacity="0.75" />
      {/* Top penalty area */}
      <rect x="90" y="20" width="220" height="92" fill="none" stroke="white" strokeWidth="1.5" opacity="0.75" />
      {/* Top penalty spot */}
      <circle cx="200" cy="130" r="3" fill="white" opacity="0.75" />

      {/* Bottom goal */}
      <rect x="152" y="558" width="96" height="14" fill="none" stroke="white" strokeWidth="1.5" opacity="0.75" />
      {/* Bottom goal area */}
      <rect x="133" y="502" width="134" height="38" fill="none" stroke="white" strokeWidth="1.5" opacity="0.75" />
      {/* Bottom penalty area */}
      <rect x="90" y="448" width="220" height="92" fill="none" stroke="white" strokeWidth="1.5" opacity="0.75" />
      {/* Bottom penalty spot */}
      <circle cx="200" cy="450" r="3" fill="white" opacity="0.75" />

      {/* Players */}
      {renderTeam(teamA, TEAM_A_Y, "#3b82f6")}
      {renderTeam(teamB, TEAM_B_Y, "#ef4444")}
    </svg>
  );
}

// ── Loading View ──────────────────────────────────────────────────────────────

function LoadingView() {
  const [dots, setDots] = useState(".");
  useEffect(() => {
    const t = setInterval(() => setDots((d) => (d.length >= 3 ? "." : d + ".")), 500);
    return () => clearInterval(t);
  }, []);

  return (
    <div className="flex flex-col items-center justify-center min-h-[62vh] gap-8">
      <span className="text-6xl animate-bounce select-none">⚽</span>
      <div className="text-center">
        <p className="text-xl font-semibold">Finding your match{dots}</p>
        <p className="text-sm text-muted-foreground mt-1">Scanning available teams nearby</p>
      </div>
    </div>
  );
}

// ── No Match View ─────────────────────────────────────────────────────────────

function NoMatchView() {
  return (
    <div className="flex flex-col items-center justify-center min-h-[62vh] gap-5 text-center px-6">
      <span className="text-5xl select-none">🔍</span>
      <div>
        <h2 className="text-xl font-bold">No opponents found</h2>
        <p className="text-muted-foreground mt-2 max-w-xs">
          Your request is now live. We&apos;ll match you as soon as a team with
          compatible criteria comes online.
        </p>
      </div>
      <p className="text-sm text-muted-foreground">
        Head to{" "}
        <Link href="/matches" className="text-primary underline underline-offset-4">
          your matches
        </Link>{" "}
        to track your open request.
      </p>
    </div>
  );
}

// ── Result View ───────────────────────────────────────────────────────────────

function ResultView({
  match,
  myTeam,
  opponentTeam,
  isCaptain,
}: {
  match: Match;
  myTeam: Team;
  opponentTeam: Team;
  isCaptain: boolean;
}) {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [accepting, setAccepting] = useState(false);

  const myElo = avgElo(myTeam.players);
  const theirElo = avgElo(opponentTeam.players);
  const eloDiff = myElo - theirElo;

  async function handleAccept() {
    const token = getToken();
    if (!token) return;
    setAccepting(true);
    setError(null);
    try {
      await matchesApi.accept(match.id, token);
      router.push("/matches");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to accept");
      setAccepting(false);
    }
  }

  async function handleDecline() {
    const token = getToken();
    if (!token) return;
    setError(null);
    try {
      await matchesApi.decline(match.id, token);
      router.push("/matches");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to decline");
    }
  }

  return (
    <div className="flex flex-col gap-6 max-w-lg mx-auto pb-8">
      {/* Header */}
      <div className="text-center pt-2">
        <p className="text-xs font-medium uppercase tracking-widest text-muted-foreground mb-1">
          Match Found
        </p>
        <h1 className="text-2xl font-bold">
          {myTeam.name} <span className="text-muted-foreground font-normal">vs</span> {opponentTeam.name}
        </h1>
        <p className="text-sm text-muted-foreground mt-1">
          {match.scheduled_date} · {match.scheduled_time.slice(0, 5)}
        </p>
      </div>

      {/* ELO comparison */}
      <div className="grid grid-cols-3 items-center text-center rounded-xl border bg-card p-5">
        <div>
          <p className="text-xs text-muted-foreground mb-1 truncate">{myTeam.name}</p>
          <p className="text-3xl font-bold text-blue-500">{myElo}</p>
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
          <p className="text-xs text-muted-foreground mb-1 truncate">{opponentTeam.name}</p>
          <p className="text-3xl font-bold text-red-500">{theirElo}</p>
          <p className="text-xs text-muted-foreground">avg ELO</p>
        </div>
      </div>

      {/* Pitch */}
      <FootballPitch teamA={myTeam.players} teamB={opponentTeam.players} />

      {/* Rosters */}
      <div className="grid grid-cols-2 gap-6 text-sm">
        <div>
          <p className="font-semibold text-blue-500 mb-2">{myTeam.name}</p>
          <div className="flex flex-col gap-1">
            {myTeam.players.map((p) => (
              <div key={p.id} className="flex items-center gap-2">
                <span className="text-xs text-muted-foreground w-7 shrink-0">{p.position}</span>
                <span className="text-sm truncate">{p.name}</span>
              </div>
            ))}
          </div>
        </div>
        <div className="text-right">
          <p className="font-semibold text-red-500 mb-2">{opponentTeam.name}</p>
          <div className="flex flex-col gap-1">
            {opponentTeam.players.map((p) => (
              <div key={p.id} className="flex items-center justify-end gap-2">
                <span className="text-sm truncate">{p.name}</span>
                <span className="text-xs text-muted-foreground w-7 shrink-0">{p.position}</span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Actions */}
      {error && <p className="text-sm text-destructive text-center">{error}</p>}

      {isCaptain ? (
        <div className="flex gap-3">
          <Button variant="outline" className="flex-1" onClick={handleDecline}>
            Decline
          </Button>
          <Button className="flex-1" onClick={handleAccept} disabled={accepting}>
            {accepting ? "Accepting…" : "Accept"}
          </Button>
        </div>
      ) : (
        <p className="text-sm text-muted-foreground text-center">
          Waiting for your captain to respond.
        </p>
      )}
    </div>
  );
}

// ── Filter Form ───────────────────────────────────────────────────────────────

function FindMatchContent() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const teamIdParam = searchParams.get("team_id");

  const [view, setView] = useState<ViewState>("filters");
  const [currentPlayer, setCurrentPlayer] = useState<Player | null>(null);
  const [myTeam, setMyTeam] = useState<Team | null>(null);
  const [opponentTeam, setOpponentTeam] = useState<Team | null>(null);
  const [foundMatch, setFoundMatch] = useState<Match | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Filter state
  const [format, setFormat] = useState<MatchFormat>("5v5");
  const [date, setDate] = useState("");
  const [timeStart, setTimeStart] = useState("");
  const [timeEnd, setTimeEnd] = useState("");
  const [lat, setLat] = useState<number | null>(null);
  const [lng, setLng] = useState<number | null>(null);
  const [radius, setRadius] = useState(10);
  const [locating, setLocating] = useState(false);

  useEffect(() => {
    const token = getToken();
    if (!token) { router.push("/login"); return; }

    playersApi.me(token).then(setCurrentPlayer).catch(console.error);
    if (teamIdParam) {
      teamsApi.get(Number(teamIdParam)).then(setMyTeam).catch(console.error);
    }
  }, [router, teamIdParam]);

  function geolocate() {
    if (!navigator.geolocation) {
      setError("Geolocation is not supported by your browser.");
      return;
    }
    setLocating(true);
    setError(null);
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        setLat(parseFloat(pos.coords.latitude.toFixed(5)));
        setLng(parseFloat(pos.coords.longitude.toFixed(5)));
        setLocating(false);
      },
      () => {
        setError("Could not get location. Please allow location access.");
        setLocating(false);
      }
    );
  }

  async function handleFindMatch() {
    if (!myTeam || lat === null || lng === null || !date || !timeStart || !timeEnd) {
      setError("Please fill in all fields and set your location.");
      return;
    }
    const token = getToken();
    if (!token) { router.push("/login"); return; }

    setError(null);
    setView("loading");

    try {
      // 1. Create match request
      const req = await matchesApi.createRequest({
        team_id: myTeam.id,
        format,
        preferred_date: date,
        time_start: timeStart,
        time_end: timeEnd,
        search_lat: lat,
        search_lng: lng,
        search_radius_km: radius,
      }, token);

      // 2. Captain auto-confirms squad
      await matchesApi.confirmSquad(req.id, token);

      // 3. Minimum loading display (feels alive)
      await new Promise<void>((resolve) => setTimeout(resolve, 2200));

      // 4. Trigger matchmaking
      const match = await matchesApi.triggerMatchmaking(req.id, token);

      // 5. Load opponent roster
      const opponentId = match.team_a_id === myTeam.id ? match.team_b_id : match.team_a_id;
      const opponent = await teamsApi.get(opponentId);

      setOpponentTeam(opponent);
      setFoundMatch(match);
      setView("result");
    } catch (err) {
      if (err instanceof ApiError && err.status === 404) {
        setView("no_match");
      } else if (err instanceof ApiError && (err.status === 400 || err.status === 409)) {
        // Request not OPEN yet — team members haven't all confirmed
        setView("filters");
        setError(err.message);
      } else {
        setView("filters");
        setError(err instanceof Error ? err.message : "Something went wrong.");
      }
    }
  }

  // ── Render sub-views ────────────────────────────────────────────────────────

  if (view === "loading") return <LoadingView />;
  if (view === "no_match") return <NoMatchView />;
  if (view === "result" && foundMatch && myTeam && opponentTeam) {
    return (
      <ResultView
        match={foundMatch}
        myTeam={myTeam}
        opponentTeam={opponentTeam}
        isCaptain={currentPlayer?.id === myTeam.captain_id}
      />
    );
  }

  // ── Filters ─────────────────────────────────────────────────────────────────

  const canSubmit = !!myTeam && lat !== null && !!date && !!timeStart && !!timeEnd && !!teamIdParam;

  return (
    <div className="flex flex-col gap-6 max-w-md mx-auto">
      <div>
        <h1 className="text-2xl font-bold">Find a Match</h1>
        {myTeam
          ? <p className="text-sm text-muted-foreground mt-0.5">{myTeam.name}</p>
          : !teamIdParam
            ? <p className="text-sm text-destructive mt-1">Navigate from your team page to start matchmaking.</p>
            : <p className="text-sm text-muted-foreground mt-0.5">Loading team…</p>
        }
      </div>

      <div className="flex flex-col gap-5">
        {/* Format */}
        <div className="grid gap-2">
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

        {/* Date */}
        <div className="grid gap-2">
          <Label htmlFor="date">Date</Label>
          <input
            id="date"
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
          />
        </div>

        {/* Time window */}
        <div className="grid grid-cols-2 gap-3">
          <div className="grid gap-2">
            <Label htmlFor="time_start">Available from</Label>
            <input
              id="time_start"
              type="time"
              value={timeStart}
              onChange={(e) => setTimeStart(e.target.value)}
              className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
            />
          </div>
          <div className="grid gap-2">
            <Label htmlFor="time_end">Until</Label>
            <input
              id="time_end"
              type="time"
              value={timeEnd}
              onChange={(e) => setTimeEnd(e.target.value)}
              className="flex h-9 w-full rounded-md border border-input bg-transparent px-3 py-1 text-sm shadow-sm transition-colors focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-ring"
            />
          </div>
        </div>

        {/* Location */}
        <div className="grid gap-2">
          <Label>Location</Label>
          <button
            type="button"
            onClick={geolocate}
            disabled={locating}
            className="flex items-center gap-2 w-full rounded-md border border-input px-3 py-2.5 text-sm text-left hover:bg-accent transition-colors disabled:opacity-50"
          >
            <span className="text-base">📍</span>
            <span className="flex-1">
              {locating ? "Locating…" : lat !== null ? "Location set" : "Use my location"}
            </span>
            {lat !== null && (
              <span className="text-xs text-muted-foreground tabular-nums">
                {lat.toFixed(3)}, {lng?.toFixed(3)}
              </span>
            )}
          </button>
        </div>

        {/* Radius */}
        <div className="grid gap-2">
          <div className="flex items-center justify-between">
            <Label htmlFor="radius">Search radius</Label>
            <span className="text-sm font-semibold tabular-nums">{radius} km</span>
          </div>
          <input
            id="radius"
            type="range"
            min={2}
            max={50}
            step={1}
            value={radius}
            onChange={(e) => setRadius(Number(e.target.value))}
            className="w-full accent-primary h-1.5 cursor-pointer"
          />
          <div className="flex justify-between text-xs text-muted-foreground">
            <span>2 km</span>
            <span>50 km</span>
          </div>
        </div>

        {error && <p className="text-sm text-destructive">{error}</p>}

        <Button
          onClick={handleFindMatch}
          disabled={!canSubmit}
          className="w-full mt-1"
          size="lg"
        >
          ▶ Find Match
        </Button>
      </div>
    </div>
  );
}

// ── Page export ───────────────────────────────────────────────────────────────

export default function FindMatchPage() {
  return (
    <Suspense fallback={<p className="text-muted-foreground">Loading…</p>}>
      <FindMatchContent />
    </Suspense>
  );
}

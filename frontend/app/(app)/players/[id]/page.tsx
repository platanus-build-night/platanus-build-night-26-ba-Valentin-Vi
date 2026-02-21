"use client";

import { useParams } from "next/navigation";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Avatar, AvatarFallback } from "@/components/ui/avatar";
import { MOCK_PLAYERS, getMockEloHistory } from "@/lib/mock-data";

const POSITION_COLOR: Record<string, string> = {
  GK:  "bg-yellow-500/15 text-yellow-400 border-yellow-500/30",
  DEF: "bg-blue-500/15  text-blue-400  border-blue-500/30",
  MID: "bg-green-500/15 text-green-400 border-green-500/30",
  FWD: "bg-red-500/15   text-red-400   border-red-500/30",
};

const RESULT_STYLE: Record<"W" | "D" | "L", string> = {
  W: "bg-green-500/15 text-green-400 border-green-500/30",
  D: "bg-yellow-500/15 text-yellow-400 border-yellow-500/30",
  L: "bg-red-500/15   text-red-400   border-red-500/30",
};

export default function PlayerProfilePage() {
  const { id } = useParams<{ id: string }>();
  const player = MOCK_PLAYERS.find((p) => p.id === Number(id));

  if (!player) {
    return (
      <div className="max-w-xl mx-auto flex flex-col gap-6">
        <h1 className="text-2xl font-bold">Player #{id}</h1>
        <p className="text-sm text-muted-foreground">Player not found.</p>
      </div>
    );
  }

  const history = getMockEloHistory(player.id);
  const winRate = Math.round((player.wins / player.matches_played) * 100);

  const stats =
    player.position === "GK"
      ? [
          { label: "Matches",      value: player.matches_played },
          { label: "Wins",         value: player.wins },
          { label: "Clean Sheets", value: player.clean_sheets },
          { label: "Win Rate",     value: `${winRate}%` },
        ]
      : player.position === "DEF"
      ? [
          { label: "Matches",      value: player.matches_played },
          { label: "Wins",         value: player.wins },
          { label: "Clean Sheets", value: player.clean_sheets },
          { label: "Assists",      value: player.assists },
        ]
      : [
          { label: "Matches", value: player.matches_played },
          { label: "Wins",    value: player.wins },
          { label: "Goals",   value: player.goals },
          { label: "Assists", value: player.assists },
        ];

  const initials = player.name
    .split(" ")
    .map((w) => w[0])
    .join("")
    .slice(0, 2)
    .toUpperCase();

  return (
    <div className="max-w-xl mx-auto flex flex-col gap-6">

      {/* Header */}
      <div className="flex items-center gap-4">
        <Avatar className="h-16 w-16 shrink-0">
          <AvatarFallback className="text-xl font-bold">{initials}</AvatarFallback>
        </Avatar>
        <div>
          <h1 className="text-2xl font-bold">{player.name}</h1>
          <div className="flex items-center gap-2 mt-1">
            <Badge variant="outline" className={POSITION_COLOR[player.position]}>
              {player.position === "GK"  ? "Goalkeeper" :
               player.position === "DEF" ? "Defender" :
               player.position === "MID" ? "Midfielder" : "Forward"}
            </Badge>
            <span className="text-sm text-muted-foreground font-semibold tabular-nums">
              {Math.round(player.elo_rating)} ELO
            </span>
          </div>
        </div>
      </div>

      {/* Stats grid */}
      <Card>
        <CardHeader><CardTitle className="text-base">Statistics</CardTitle></CardHeader>
        <CardContent>
          <div className="grid grid-cols-4 gap-4 text-center">
            {stats.map((s) => (
              <div key={s.label}>
                <p className="text-2xl font-bold tabular-nums">{s.value}</p>
                <p className="text-xs text-muted-foreground mt-0.5 leading-tight">{s.label}</p>
              </div>
            ))}
          </div>
        </CardContent>
      </Card>

      {/* Recent matches */}
      <Card>
        <CardHeader><CardTitle className="text-base">Recent matches</CardTitle></CardHeader>
        <CardContent className="flex flex-col divide-y divide-border px-2">
          {history.map((h, i) => (
            <div key={i} className="flex items-center gap-3 py-2.5 px-2">
              <Badge
                variant="outline"
                className={`text-xs w-7 justify-center shrink-0 ${RESULT_STYLE[h.result]}`}
              >
                {h.result}
              </Badge>
              <span className="text-sm flex-1 text-muted-foreground">{h.opponent}</span>
              <span className={`text-sm font-semibold tabular-nums w-10 text-right ${h.delta > 0 ? "text-green-400" : "text-red-400"}`}>
                {h.delta > 0 ? `+${h.delta}` : h.delta}
              </span>
              <span className="text-xs text-muted-foreground tabular-nums w-12 text-right">
                {h.elo}
              </span>
            </div>
          ))}
        </CardContent>
      </Card>

    </div>
  );
}

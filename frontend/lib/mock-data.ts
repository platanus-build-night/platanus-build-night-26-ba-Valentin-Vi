export type MockPosition = "GK" | "DEF" | "MID" | "FWD";

export interface MockPlayer {
  id: number;
  name: string;
  position: MockPosition;
  elo_rating: number;
  matches_played: number;
  wins: number;
  goals: number;
  assists: number;
  clean_sheets: number;
}

export const MOCK_PLAYERS: MockPlayer[] = [
  { id: 101, name: "Marcus Fernandez", position: "GK",  elo_rating: 1240, matches_played: 34, wins: 20, goals: 0,  assists: 1,  clean_sheets: 12 },
  { id: 102, name: "Luca Bianchi",     position: "DEF", elo_rating: 1180, matches_played: 28, wins: 15, goals: 2,  assists: 4,  clean_sheets: 9  },
  { id: 103, name: "Kai Müller",       position: "DEF", elo_rating: 1210, matches_played: 31, wins: 18, goals: 3,  assists: 5,  clean_sheets: 10 },
  { id: 104, name: "Yusuf Okafor",     position: "DEF", elo_rating: 1155, matches_played: 22, wins: 11, goals: 1,  assists: 2,  clean_sheets: 6  },
  { id: 105, name: "Tom Eriksen",      position: "MID", elo_rating: 1290, matches_played: 40, wins: 24, goals: 8,  assists: 14, clean_sheets: 0  },
  { id: 106, name: "Adrien Costa",     position: "MID", elo_rating: 1320, matches_played: 45, wins: 28, goals: 11, assists: 18, clean_sheets: 0  },
  { id: 107, name: "Rafa Santos",      position: "MID", elo_rating: 1275, matches_played: 38, wins: 22, goals: 7,  assists: 12, clean_sheets: 0  },
  { id: 108, name: "Dani Morales",     position: "FWD", elo_rating: 1380, matches_played: 52, wins: 31, goals: 34, assists: 11, clean_sheets: 0  },
  { id: 109, name: "Jamie Walsh",      position: "FWD", elo_rating: 1350, matches_played: 47, wins: 27, goals: 28, assists: 9,  clean_sheets: 0  },
  { id: 110, name: "Leon Dupont",      position: "FWD", elo_rating: 1310, matches_played: 41, wins: 23, goals: 22, assists: 8,  clean_sheets: 0  },
  { id: 111, name: "Nico Reyes",       position: "MID", elo_rating: 1265, matches_played: 36, wins: 21, goals: 6,  assists: 11, clean_sheets: 0  },
  { id: 112, name: "Sam Osei",         position: "DEF", elo_rating: 1195, matches_played: 27, wins: 14, goals: 2,  assists: 3,  clean_sheets: 7  },
];

/** Returns 7–9 players deterministically seeded by team ID */
export function getMockRoster(teamId: number): MockPlayer[] {
  const start = (teamId * 3) % MOCK_PLAYERS.length;
  const count = 7 + (teamId % 3); // 7, 8, or 9
  const result: MockPlayer[] = [];
  for (let i = 0; i < count; i++) {
    result.push(MOCK_PLAYERS[(start + i) % MOCK_PLAYERS.length]);
  }
  return result;
}

const MOCK_OPPONENTS = [
  "Red Devils FC", "City Kings", "United Rovers",
  "North End FC", "The Hammers", "AFC Dynamo",
  "Riverside FC", "Eastside United",
];

export interface EloHistoryEntry {
  delta: number;
  opponent: string;
  result: "W" | "D" | "L";
  elo: number;
}

/** Generates 5 mock recent-match ELO history entries for a player */
export function getMockEloHistory(playerId: number): EloHistoryEntry[] {
  const player = MOCK_PLAYERS.find((p) => p.id === playerId);
  const baseElo = player?.elo_rating ?? 1200;
  const base = [12, -8, 15, 6, -10];
  const deltas = base.map((d, i) => d + (((playerId * (i + 1) * 7) % 7) - 3));

  let elo = baseElo;
  return deltas.map((delta, i) => {
    const result: "W" | "D" | "L" = delta > 5 ? "W" : delta > -3 ? "D" : "L";
    const opponent = MOCK_OPPONENTS[(playerId + i * 3) % MOCK_OPPONENTS.length];
    const entry: EloHistoryEntry = { delta, opponent, result, elo };
    elo -= delta;
    return entry;
  });
}

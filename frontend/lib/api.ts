import type {
  EloHistory,
  Field,
  FieldCreate,
  FieldUpdate,
  FillInProposal,
  FillInProposalDetail,
  Invite,
  JoinRequest,
  LoginInput,
  Match,
  MatchDetail,
  MatchRequest,
  MatchRequestCreate,
  MatchResultInput,
  Player,
  PlayerPublic,
  PlayerUpdate,
  RegisterInput,
  SoloLookupRequest,
  SoloLookupRequestCreate,
  SquadConfirmation,
  SquadStatus_,
  Team,
  TeamCreate,
  TeamLeaderboard,
  Token,
} from "@/types";

const BASE_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(
  path: string,
  options: RequestInit = {},
  token?: string
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) headers["Authorization"] = `Bearer ${token}`;

  const res = await fetch(`${BASE_URL}${path}`, { ...options, headers });

  if (!res.ok) {
    const body = await res.json().catch(() => ({ detail: res.statusText }));
    throw new ApiError(res.status, body.detail ?? res.statusText);
  }

  if (res.status === 204) return undefined as T;
  return res.json() as Promise<T>;
}

// ── Auth ──────────────────────────────────────────────────────────────────────

export const auth = {
  /** POST /auth/register — returns Token */
  register: (body: RegisterInput) =>
    request<Token>("/auth/register", { method: "POST", body: JSON.stringify(body) }),

  /** POST /auth/login — returns Token */
  login: (body: LoginInput) =>
    request<Token>("/auth/login", { method: "POST", body: JSON.stringify(body) }),
};

// ── Players ───────────────────────────────────────────────────────────────────

export const players = {
  /** GET /players/me — full player profile (auth required) */
  me: (token: string) =>
    request<Player>("/players/me", {}, token),

  /** PUT /players/me — update name/position (auth required) */
  update: (body: PlayerUpdate, token: string) =>
    request<Player>("/players/me", { method: "PUT", body: JSON.stringify(body) }, token),

  /** GET /players/{player_id} — public profile (no auth) */
  get: (playerId: number) =>
    request<PlayerPublic>(`/players/${playerId}`),

  /** GET /players/{player_id}/elo — ELO history (no auth) */
  eloHistory: (playerId: number) =>
    request<EloHistory[]>(`/players/${playerId}/elo`),

  /** GET /players/me/invites — pending invites for current player (auth required) */
  myInvites: (token: string) =>
    request<Invite[]>("/players/me/invites", {}, token),

  /** GET /players/me/teams — teams the current player belongs to (auth required) */
  myTeams: (token: string) =>
    request<Team[]>("/players/me/teams", {}, token),
};

// ── Teams ─────────────────────────────────────────────────────────────────────

export const teams = {
  /** POST /teams/ — create team; captain = requesting player (auth required) */
  create: (body: TeamCreate, token: string) =>
    request<Team>("/teams/", { method: "POST", body: JSON.stringify(body) }, token),

  /** GET /teams/leaderboard — top teams by avg ELO (no auth); limit default 20 */
  leaderboard: (limit = 20) =>
    request<TeamLeaderboard[]>(`/teams/leaderboard?limit=${limit}`),

  /** GET /teams/ — list/search teams; optional name filter (no auth) */
  list: (name?: string) => {
    const qs = name ? `?name=${encodeURIComponent(name)}` : "";
    return request<Team[]>(`/teams/${qs}`);
  },

  /** GET /teams/{team_id} — team info + roster (no auth) */
  get: (teamId: number) =>
    request<Team>(`/teams/${teamId}`),

  /** POST /teams/{team_id}/invite — captain sends invite to a player (auth required) */
  invite: (teamId: number, playerId: number, token: string) =>
    request<Invite>(`/teams/${teamId}/invite`, {
      method: "POST",
      body: JSON.stringify({ player_id: playerId }),
    }, token),

  /** POST /teams/{team_id}/join — player sends join request (auth required; team must be open) */
  join: (teamId: number, token: string) =>
    request<JoinRequest>(`/teams/${teamId}/join`, { method: "POST", body: JSON.stringify({}) }, token),

  /** GET /teams/{team_id}/join-requests — captain lists pending join requests (auth required) */
  listJoinRequests: (teamId: number, token: string) =>
    request<JoinRequest[]>(`/teams/${teamId}/join-requests`, {}, token),
};

// ── Invites ───────────────────────────────────────────────────────────────────

export const invites = {
  /** POST /invites/{invite_id}/accept (auth required) */
  accept: (inviteId: number, token: string) =>
    request<Invite>(`/invites/${inviteId}/accept`, { method: "POST" }, token),

  /** POST /invites/{invite_id}/decline (auth required) */
  decline: (inviteId: number, token: string) =>
    request<Invite>(`/invites/${inviteId}/decline`, { method: "POST" }, token),
};

// ── Join Requests ─────────────────────────────────────────────────────────────

export const joinRequests = {
  /** POST /join-requests/{jr_id}/accept — captain accepts (auth required) */
  accept: (jrId: number, token: string) =>
    request<JoinRequest>(`/join-requests/${jrId}/accept`, { method: "POST" }, token),

  /** POST /join-requests/{jr_id}/decline — captain declines (auth required) */
  decline: (jrId: number, token: string) =>
    request<JoinRequest>(`/join-requests/${jrId}/decline`, { method: "POST" }, token),
};

// ── Fields ────────────────────────────────────────────────────────────────────

export const fields = {
  /** POST /fields/ — field owner creates a field (auth required, FIELD_OWNER only) */
  create: (body: FieldCreate, token: string) =>
    request<Field>("/fields/", { method: "POST", body: JSON.stringify(body) }, token),

  /**
   * GET /fields/ — browse fields (no auth)
   * Geo filter: provide lat + lng + radius_km to filter by distance.
   * available_formats is stored as JSON string in DB, deserialized to list[] in response.
   */
  browse: (params?: { lat?: number; lng?: number; radius_km?: number }) => {
    const qs = params
      ? "?" + new URLSearchParams(
          Object.entries(params)
            .filter(([, v]) => v != null)
            .map(([k, v]) => [k, String(v)])
        ).toString()
      : "";
    return request<Field[]>(`/fields/${qs}`);
  },

  /** GET /fields/{field_id} — single field (no auth) */
  get: (fieldId: number) =>
    request<Field>(`/fields/${fieldId}`),

  /** PUT /fields/{field_id} — field owner updates (auth required, must be owner) */
  update: (fieldId: number, body: FieldUpdate, token: string) =>
    request<Field>(`/fields/${fieldId}`, { method: "PUT", body: JSON.stringify(body) }, token),
};

// ── Matches ───────────────────────────────────────────────────────────────────

export const matches = {
  /**
   * POST /matches/requests — any team member posts a request (auth required)
   * Status starts as AWAITING_SQUAD. Squad members must confirm before matchmaking.
   */
  createRequest: (body: MatchRequestCreate, token: string) =>
    request<MatchRequest>("/matches/requests", { method: "POST", body: JSON.stringify(body) }, token),

  /**
   * GET /matches/requests/me — OPEN or AWAITING_SQUAD requests for current player's teams (auth required)
   */
  myRequests: (token: string) =>
    request<MatchRequest[]>("/matches/requests/me", {}, token),

  /**
   * DELETE /matches/requests/{request_id} — cancel request (auth required, must be team member)
   * Cancellable only when status is OPEN or AWAITING_SQUAD.
   */
  cancelRequest: (requestId: number, token: string) =>
    request<void>(`/matches/requests/${requestId}`, { method: "DELETE" }, token),

  /**
   * POST /matches/requests/{request_id}/match — trigger matchmaking (auth required, must be captain)
   * Request must be OPEN (squad confirmed). Returns 404 if no opponent found.
   */
  triggerMatchmaking: (requestId: number, token: string) =>
    request<Match>(`/matches/requests/${requestId}/match`, { method: "POST" }, token),

  // ── Squad ──────────────────────────────────────────────────────────────────

  /** GET /matches/requests/{request_id}/squad — view squad confirmation status (auth required) */
  getSquad: (requestId: number, token: string) =>
    request<SquadStatus_>(`/matches/requests/${requestId}/squad`, {}, token),

  /**
   * POST /matches/requests/{request_id}/squad/confirm — player confirms availability (auth required)
   * When all team members confirm → request transitions AWAITING_SQUAD → OPEN automatically.
   */
  confirmSquad: (requestId: number, token: string) =>
    request<SquadConfirmation>(`/matches/requests/${requestId}/squad/confirm`, { method: "POST" }, token),

  /** POST /matches/requests/{request_id}/squad/withdraw — player withdraws (auth required) */
  withdrawSquad: (requestId: number, token: string) =>
    request<SquadConfirmation>(`/matches/requests/${requestId}/squad/withdraw`, { method: "POST" }, token),

  // ── Result ─────────────────────────────────────────────────────────────────

  /**
   * POST /matches/{match_id}/result — captain of either team submits score (auth required)
   * Idempotent: submitting again after elo_applied=true has no effect.
   * Triggers ELO update for all squad players.
   */
  submitResult: (matchId: number, body: MatchResultInput, token: string) =>
    request<Match>(`/matches/${matchId}/result`, { method: "POST", body: JSON.stringify(body) }, token),

  /** GET /matches/ — all matches for current player's teams (auth required) */
  myMatches: (token: string) =>
    request<Match[]>("/matches/", {}, token),

  /** GET /matches/{match_id} — full match detail with team rosters (no auth) */
  get: (matchId: number) =>
    request<MatchDetail>(`/matches/${matchId}`),

  /** POST /matches/{match_id}/accept — captain accepts proposed match (auth required) */
  accept: (matchId: number, token: string) =>
    request<Match>(`/matches/${matchId}/accept`, { method: "POST" }, token),

  /** POST /matches/{match_id}/decline — captain declines proposed match (auth required) */
  decline: (matchId: number, token: string) =>
    request<Match>(`/matches/${matchId}/decline`, { method: "POST" }, token),

  /** PATCH /matches/requests/{id} — captain toggles accepts_fill_ins (auth required) */
  patchRequest: (requestId: number, body: { accepts_fill_ins?: boolean }, token: string) =>
    request<MatchRequest>(`/matches/requests/${requestId}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }, token),
};

// ── Solo / Fill-in ────────────────────────────────────────────────────────────

export const solo = {
  /** POST /solo/requests — create a solo lookup request (auth required) */
  createRequest: (body: SoloLookupRequestCreate, token: string) =>
    request<SoloLookupRequest>("/solo/requests", {
      method: "POST",
      body: JSON.stringify(body),
    }, token),

  /** DELETE /solo/requests/{id} — cancel an open solo request (auth required) */
  cancelRequest: (requestId: number, token: string) =>
    request<void>(`/solo/requests/${requestId}`, { method: "DELETE" }, token),

  /** POST /solo/requests/{id}/match — trigger matchmaking for a solo request (auth required) */
  triggerMatchmaking: (requestId: number, token: string) =>
    request<FillInProposal>(`/solo/requests/${requestId}/match`, { method: "POST" }, token),

  /** GET /solo/proposals/me — list all proposals for the current player (auth required) */
  myProposals: (token: string) =>
    request<FillInProposal[]>("/solo/proposals/me", {}, token),

  /** GET /solo/proposals/{id} — full pitch-view detail; checks expiry on read (auth required) */
  getProposal: (proposalId: number, token: string) =>
    request<FillInProposalDetail>(`/solo/proposals/${proposalId}`, {}, token),

  /** POST /solo/proposals/{id}/accept — instantly join the squad (auth required) */
  acceptProposal: (proposalId: number, token: string) =>
    request<FillInProposal>(`/solo/proposals/${proposalId}/accept`, { method: "POST" }, token),

  /** POST /solo/proposals/{id}/decline — decline and re-queue solo request (auth required) */
  declineProposal: (proposalId: number, token: string) =>
    request<FillInProposal>(`/solo/proposals/${proposalId}/decline`, { method: "POST" }, token),
};

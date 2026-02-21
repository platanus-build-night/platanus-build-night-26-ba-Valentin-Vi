// ── Enums ─────────────────────────────────────────────────────────────────────

export type UserType = "PLAYER" | "FIELD_OWNER";
export type Position = "GK" | "DEF" | "MID" | "FWD";
export type InviteStatus = "PENDING" | "ACCEPTED" | "DECLINED";
export type JoinRequestStatus = "PENDING" | "ACCEPTED" | "DECLINED";
export type MatchFormat = "5v5" | "7v7" | "11v11";
export type RequestStatus = "AWAITING_SQUAD" | "OPEN" | "MATCHED" | "CANCELLED";
export type MatchStatus = "PROPOSED" | "SCHEDULED" | "PLAYED" | "CANCELLED";
export type SquadStatus = "PENDING" | "CONFIRMED" | "DECLINED" | "WITHDRAWN" | "NO_SHOW";
export type SoloStatus = "OPEN" | "MATCHED" | "CANCELLED";
export type ProposalStatus = "PENDING" | "ACCEPTED" | "DECLINED" | "EXPIRED";

// ── Auth ──────────────────────────────────────────────────────────────────────

export interface Token {
  access_token: string;
  token_type: string;
}

export interface RegisterInput {
  email: string;
  password: string;
  user_type: UserType;
  name: string;
  position?: Position; // required if user_type === "PLAYER"
}

export interface LoginInput {
  email: string;
  password: string;
}

// ── Player ────────────────────────────────────────────────────────────────────

/** Full player object — returned for authenticated /players/me */
export interface Player {
  id: number;
  user_id: number;
  name: string;
  position: Position;
  elo_rating: number;
  matches_played: number;
  no_show_count: number;
  is_banned: boolean;
  ban_until: string | null; // ISO datetime string
}

/** Public player object — returned for unauthenticated GET /players/{id} */
export interface PlayerPublic {
  id: number;
  name: string;
  position: Position;
  elo_rating: number;
  matches_played: number;
}

export interface PlayerUpdate {
  name?: string;
  position?: Position;
}

// ── ELO History ───────────────────────────────────────────────────────────────

export interface EloHistory {
  id: number;
  player_id: number;
  match_id: number;
  elo_before: number;
  elo_after: number;
  delta: number;
  created_at: string;
}

// ── Team ──────────────────────────────────────────────────────────────────────

export interface Team {
  id: number;
  name: string;
  captain_id: number;
  is_open: boolean;
  created_at: string;
  players: Player[];
}

export interface TeamLeaderboard {
  id: number;
  name: string;
  captain_id: number;
  is_open: boolean;
  player_count: number;
  avg_elo: number;
}

export interface TeamCreate {
  name: string;
  is_open?: boolean; // default true
}

// ── Invite ────────────────────────────────────────────────────────────────────

export interface Invite {
  id: number;
  team_id: number;
  inviter_id: number;
  invited_player_id: number;
  status: InviteStatus;
  created_at: string;
}

// ── Join Request ──────────────────────────────────────────────────────────────

export interface JoinRequest {
  id: number;
  team_id: number;
  player_id: number;
  status: JoinRequestStatus;
  created_at: string;
}

// ── Field ─────────────────────────────────────────────────────────────────────

export interface Field {
  id: number;
  owner_id: number;
  name: string;
  description: string | null;
  address: string | null;
  latitude: number;
  longitude: number;
  is_active: boolean;
  min_age: number | null;
  max_age: number | null;
  min_elo: number | null;
  max_elo: number | null;
  price_per_match: number | null;
  available_formats: string[] | null;
}

export interface FieldCreate {
  name: string;
  description?: string;
  address?: string;
  latitude: number;
  longitude: number;
  min_age?: number;
  max_age?: number;
  min_elo?: number;
  max_elo?: number;
  price_per_match?: number;
  available_formats?: string[];
}

export interface FieldUpdate {
  name?: string;
  description?: string;
  address?: string;
  latitude?: number;
  longitude?: number;
  is_active?: boolean;
  min_age?: number;
  max_age?: number;
  min_elo?: number;
  max_elo?: number;
  price_per_match?: number;
  available_formats?: string[];
}

// ── Squad ─────────────────────────────────────────────────────────────────────

export interface SquadConfirmation {
  id: number;
  match_request_id: number;
  player_id: number;
  status: SquadStatus;
  created_at: string;
}

export interface SquadStatus_ {
  request_id: number;
  confirmations: SquadConfirmation[];
}

// ── Match ─────────────────────────────────────────────────────────────────────

export interface MatchRequest {
  id: number;
  team_id: number;
  format: MatchFormat;
  preferred_date: string;   // "YYYY-MM-DD"
  time_start: string;       // "HH:MM:SS"
  time_end: string;         // "HH:MM:SS"
  search_lat: number;
  search_lng: number;
  search_radius_km: number;
  status: RequestStatus;
  confirmed_squad_elo: number | null;
  required_players: number;
  accepts_fill_ins: boolean;
  created_at: string;
}

export interface MatchRequestCreate {
  team_id: number;
  format: MatchFormat;
  preferred_date: string;   // "YYYY-MM-DD"
  time_start: string;       // "HH:MM:SS"
  time_end: string;         // "HH:MM:SS"
  search_lat: number;
  search_lng: number;
  search_radius_km?: number; // default 10
  accepts_fill_ins?: boolean;
}

// ── Solo / Fill-in ────────────────────────────────────────────────────────────

export interface SoloLookupRequest {
  id: number;
  player_id: number;
  format: MatchFormat;
  preferred_date: string;
  time_start: string;
  time_end: string;
  search_lat: number;
  search_lng: number;
  search_radius_km: number;
  status: SoloStatus;
  created_at: string;
}

export interface SoloLookupRequestCreate {
  format: MatchFormat;
  preferred_date: string;
  time_start: string;
  time_end: string;
  search_lat: number;
  search_lng: number;
  search_radius_km?: number;
}

export interface FillInProposal {
  id: number;
  solo_request_id: number;
  match_request_id: number;
  team_id: number;
  player_id: number;
  elo_snapshot_team: number;
  status: ProposalStatus;
  expires_at: string;       // ISO datetime UTC
  created_at: string;
}

export interface SquadSlot {
  player_id: number | null;
  name: string | null;
  position: string | null;
  elo_rating: number | null;
  confirmed: boolean;
}

export interface NearestField {
  id: number;
  name: string;
  address: string | null;
  latitude: number;
  longitude: number;
  price_per_match: number | null;
}

export interface FillInProposalDetail {
  id: number;
  status: ProposalStatus;
  expires_at: string;
  format: MatchFormat;
  preferred_date: string;
  time_start: string;
  time_end: string;
  team_id: number;
  team_name: string;
  team_elo: number;
  team_elo_with_you: number;
  open_slots_remaining: number;
  your_position: string;
  your_elo: number;
  squad: SquadSlot[];
  nearest_field: NearestField | null;
}

export interface Match {
  id: number;
  request_a_id: number;
  request_b_id: number;
  team_a_id: number;
  team_b_id: number;
  field_id: number | null;
  scheduled_date: string;   // "YYYY-MM-DD"
  scheduled_time: string;   // "HH:MM:SS"
  status: MatchStatus;
  score_a: number | null;
  score_b: number | null;
  elo_applied: boolean;
}

export interface MatchResultInput {
  score_a: number;
  score_b: number;
}

export interface MatchTeam {
  id: number;
  name: string;
  captain_id: number;
  players: PlayerPublic[];
}

export interface MatchDetail extends Match {
  team_a: MatchTeam;
  team_b: MatchTeam;
}

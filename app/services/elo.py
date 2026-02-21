from app.models.player import Player, Position

POSITION_WEIGHTS: dict[Position, float] = {
    Position.GK: 1.3,
    Position.FWD: 1.1,
    Position.DEF: 1.0,
    Position.MID: 1.0,
}

K_PLACEMENT = 64
K_STANDARD = 32
ALPHA = 0.4       # blend weight for individual performance score
N_PLACEMENT = 10  # matches before switching to standard K


def calculate_team_elo(players: list[Player]) -> float:
    """Weighted average ELO for a squad."""
    if not players:
        return 1000.0
    total_weighted = sum(p.elo_rating * POSITION_WEIGHTS[p.position] for p in players)
    total_weights = sum(POSITION_WEIGHTS[p.position] for p in players)
    return total_weighted / total_weights


def expected_score(player_elo: float, opponent_team_elo: float) -> float:
    """Expected score (win probability) for a player against an opponent team."""
    return 1.0 / (1.0 + 10 ** ((opponent_team_elo - player_elo) / 400))


def calculate_k_factor(matches_played: int) -> int:
    """Higher K during placement matches, standard K afterwards."""
    return K_PLACEMENT if matches_played < N_PLACEMENT else K_STANDARD


def calculate_individual_elo_delta(
    player_elo: float,
    opponent_team_elo: float,
    actual_result: float,       # 1.0 = win, 0.5 = draw, 0.0 = loss
    performance_score: float,   # 0.0–1.0 individual performance metric
    matches_played: int,
) -> float:
    """
    Compute individual ELO delta blending team result with individual performance.

    blended = (1 - ALPHA) * actual_result + ALPHA * performance_score
    delta = K * (blended - expected_score)
    """
    k = calculate_k_factor(matches_played)
    exp = expected_score(player_elo, opponent_team_elo)
    blended = (1 - ALPHA) * actual_result + ALPHA * performance_score
    return k * (blended - exp)

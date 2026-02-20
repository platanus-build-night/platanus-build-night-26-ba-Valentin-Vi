from app.models.player import Player, Position

POSITION_WEIGHTS: dict[Position, float] = {
    Position.GK: 1.3,
    Position.FWD: 1.1,
    Position.DEF: 1.0,
    Position.MID: 1.0,
}


def calculate_team_elo(players: list[Player]) -> float:
    """Weighted average ELO for a squad."""
    if not players:
        return 1000.0
    total_weighted = sum(p.elo_rating * POSITION_WEIGHTS[p.position] for p in players)
    total_weights = sum(POSITION_WEIGHTS[p.position] for p in players)
    return total_weighted / total_weights

import pytest
from types import SimpleNamespace

from app.services.geo import haversine, bounding_box
from app.services.elo import calculate_team_elo, POSITION_WEIGHTS
from app.models.player import Position


# ── geo ───────────────────────────────────────────────────────────────────────

def test_haversine_same_point():
    assert haversine(51.5, -0.1, 51.5, -0.1) == pytest.approx(0.0, abs=1e-6)


def test_haversine_known_distance():
    # London → Paris ≈ 340 km
    dist = haversine(51.5074, -0.1278, 48.8566, 2.3522)
    assert 330 < dist < 350


def test_bounding_box_symmetry():
    min_lat, max_lat, min_lng, max_lng = bounding_box(51.5, -0.1, 10)
    assert min_lat < 51.5 < max_lat
    assert min_lng < -0.1 < max_lng


def test_bounding_box_radius():
    # Corner of the bounding box should be slightly > radius
    min_lat, max_lat, min_lng, max_lng = bounding_box(51.5, -0.1, 10)
    # Center to edge along lat axis ≈ 10 km
    dist_to_edge = haversine(51.5, -0.1, min_lat, -0.1)
    assert 9.5 < dist_to_edge < 10.5


# ── elo ───────────────────────────────────────────────────────────────────────

def _make_player(position: Position, elo: float) -> SimpleNamespace:
    return SimpleNamespace(position=position, elo_rating=elo)


def test_elo_empty_squad():
    assert calculate_team_elo([]) == 1000.0


def test_elo_single_player():
    p = _make_player(Position.GK, 1200.0)
    # Weight doesn't change single-player result
    assert calculate_team_elo([p]) == pytest.approx(1200.0)


def test_elo_equal_ratings():
    players = [_make_player(pos, 1000.0) for pos in Position]
    assert calculate_team_elo(players) == pytest.approx(1000.0)


def test_elo_gk_weight():
    # GK (1.3) at 2000, MID (1.0) at 1000 → weighted avg
    players = [_make_player(Position.GK, 2000.0), _make_player(Position.MID, 1000.0)]
    expected = (2000 * 1.3 + 1000 * 1.0) / (1.3 + 1.0)
    assert calculate_team_elo(players) == pytest.approx(expected)


def test_elo_all_positions_weighted():
    players = [
        _make_player(Position.GK, 1400.0),
        _make_player(Position.DEF, 1000.0),
        _make_player(Position.MID, 1000.0),
        _make_player(Position.FWD, 1100.0),
    ]
    weights = {Position.GK: 1.3, Position.DEF: 1.0, Position.MID: 1.0, Position.FWD: 1.1}
    total_w = sum(weights[p.position] for p in players)
    total_welo = sum(p.elo_rating * weights[p.position] for p in players)
    assert calculate_team_elo(players) == pytest.approx(total_welo / total_w)

import pytest
from types import SimpleNamespace

from app.models.player import Position
from app.services.elo import (
    ALPHA,
    K_PLACEMENT,
    K_STANDARD,
    N_PLACEMENT,
    calculate_individual_elo_delta,
    calculate_k_factor,
    calculate_team_elo,
    expected_score,
)


def _player(pos: Position, elo: float) -> SimpleNamespace:
    return SimpleNamespace(position=pos, elo_rating=elo)


# ── expected_score ─────────────────────────────────────────────────────────────

def test_expected_score_equal():
    # Equal ELO → 0.5
    assert expected_score(1000.0, 1000.0) == pytest.approx(0.5)


def test_expected_score_higher_player():
    # Player significantly stronger → closer to 1.0
    es = expected_score(1400.0, 1000.0)
    assert es > 0.9


def test_expected_score_weaker_player():
    # Player much weaker → closer to 0.0
    es = expected_score(1000.0, 1400.0)
    assert es < 0.1


def test_expected_score_symmetry():
    # expected(a, b) + expected(b, a) == 1
    a, b = 1200.0, 1050.0
    assert expected_score(a, b) + expected_score(b, a) == pytest.approx(1.0)


# ── calculate_k_factor ─────────────────────────────────────────────────────────

def test_k_factor_placement():
    assert calculate_k_factor(0) == K_PLACEMENT
    assert calculate_k_factor(N_PLACEMENT - 1) == K_PLACEMENT


def test_k_factor_standard():
    assert calculate_k_factor(N_PLACEMENT) == K_STANDARD
    assert calculate_k_factor(100) == K_STANDARD


# ── calculate_individual_elo_delta ────────────────────────────────────────────

def test_delta_positive_on_win():
    # Win against equal opponent → positive delta
    delta = calculate_individual_elo_delta(
        player_elo=1000.0,
        opponent_team_elo=1000.0,
        actual_result=1.0,
        performance_score=1.0,
        matches_played=0,
    )
    assert delta > 0


def test_delta_negative_on_loss():
    delta = calculate_individual_elo_delta(
        player_elo=1000.0,
        opponent_team_elo=1000.0,
        actual_result=0.0,
        performance_score=0.0,
        matches_played=0,
    )
    assert delta < 0


def test_delta_near_zero_on_draw_equal():
    # Draw against equal opponent → ~0
    delta = calculate_individual_elo_delta(
        player_elo=1000.0,
        opponent_team_elo=1000.0,
        actual_result=0.5,
        performance_score=0.5,
        matches_played=20,
    )
    assert delta == pytest.approx(0.0, abs=1e-6)


def test_delta_uses_placement_k():
    delta_new = calculate_individual_elo_delta(1000, 1000, 1.0, 1.0, matches_played=0)
    delta_vet = calculate_individual_elo_delta(1000, 1000, 1.0, 1.0, matches_played=100)
    # New player gets larger delta
    assert delta_new > delta_vet


def test_delta_blends_alpha():
    # With perfect performance on a loss (result=0, perf=1), delta should be
    # less negative than a loss with poor performance.
    delta_good_perf = calculate_individual_elo_delta(1000, 1000, 0.0, 1.0, 20)
    delta_poor_perf = calculate_individual_elo_delta(1000, 1000, 0.0, 0.0, 20)
    assert delta_good_perf > delta_poor_perf

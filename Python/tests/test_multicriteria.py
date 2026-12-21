"""Tests unitaires pour l'évaluation multicritère des filières lactose."""

from Python.models.multicriteria import WEIGHT_PRESETS, evaluate_multicriteria
from Python.models.scenarios import DEFAULT_PARAMETERS


def test_evaluate_multicriteria_returns_four_ranked_items():
    ranked = evaluate_multicriteria(DEFAULT_PARAMETERS, WEIGHT_PRESETS["Équilibré"])
    assert len(ranked) == 4
    ranks = [item["rank"] for item in ranked]
    assert ranks == [1, 2, 3, 4]
    scores = [item["score"] for item in ranked]
    assert scores == sorted(scores, reverse=True)
    assert all(0.0 <= s <= 100.0 for s in scores)


def test_weight_presets_change_scores():
    r_yield = evaluate_multicriteria(DEFAULT_PARAMETERS, WEIGHT_PRESETS["Rendement Lactose Max"])
    r_energy = evaluate_multicriteria(DEFAULT_PARAMETERS, WEIGHT_PRESETS["Sobriété Énergétique"])

    scores_yield = {item["id"]: item["score"] for item in r_yield}
    scores_energy = {item["id"]: item["score"] for item in r_energy}
    assert scores_yield != scores_energy


def test_zero_weights_fallback_is_safe():
    zero_w = {
        "yield_purity": 0.0,
        "energy_sobriety": 0.0,
        "coproduct_recovery": 0.0,
        "simplicity": 0.0,
    }
    ranked = evaluate_multicriteria(DEFAULT_PARAMETERS, zero_w)
    assert len(ranked) == 4
    assert all(item["score"] > 0.0 for item in ranked)

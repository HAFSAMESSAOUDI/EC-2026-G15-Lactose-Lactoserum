import math
import pytest

from Python.models.balances import COMPONENTS, Stream, check_mass_balance
from Python.models.solver import simulate_process


def test_whey_total_flow():
    whey = Stream(
        name="WHEY",
        flows={
            "eau": 938,
            "lactose": 43,
            "proteines": 10,
            "mineraux": 9,
        },
    )

    assert whey.total_flow == pytest.approx(1000.0)
    assert whey.dry_matter_flow == pytest.approx(62.0)
    assert whey.dry_matter_fraction == pytest.approx(0.062)
    assert sum(whey.mass_fractions.values()) == pytest.approx(1.0)


def test_stream_normalizes_missing_components():
    vapor = Stream("VAPEUR", {"eau": 174.0})
    assert set(vapor.flows.keys()) == set(COMPONENTS)
    assert vapor.flows["lactose"] == 0.0
    assert vapor.flows["proteines"] == 0.0
    assert vapor.flows["mineraux"] == 0.0


def test_mass_balance_balanced():
    inlet = [Stream("FEED", {"eau": 100, "lactose": 10})]
    outlets = [
        Stream("PRODUCT", {"eau": 80, "lactose": 10}),
        Stream("VAPOR", {"eau": 20}),
    ]

    result = check_mass_balance(inlet, outlets)

    assert result["is_balanced"] is True
    assert result["relative_error_percent"] == 0.0
    assert all(err == 0.0 for err in result["component_errors_kg_h"].values())


def test_mass_balance_detects_component_swap():
    """Un bilan global nul peut masquer une erreur par composant : vérif stricte."""
    inlet = [Stream("FEED", {"eau": 100, "lactose": 10})]
    outlets = [Stream("BAD_OUT", {"eau": 105, "lactose": 5})]

    result = check_mass_balance(inlet, outlets)

    assert result["error_kg_h"] == pytest.approx(0.0)
    assert result["is_balanced"] is False
    assert result["component_errors_kg_h"]["eau"] == pytest.approx(-5.0)
    assert result["component_errors_kg_h"]["lactose"] == pytest.approx(5.0)


def test_negative_flow():
    with pytest.raises(ValueError):
        Stream("BAD", {"eau": -10})


def test_nan_and_inf_flows_rejected():
    with pytest.raises(ValueError):
        Stream("BAD", {"eau": float("nan")})
    with pytest.raises(ValueError):
        Stream("BAD", {"eau": float("inf")})


def test_bool_flow_rejected():
    with pytest.raises(TypeError):
        Stream("BAD", {"eau": True})


def test_unknown_component():
    with pytest.raises(ValueError):
        Stream("BAD", {"sucre": 10})


def test_invalid_balance_tolerance():
    s = Stream("S", {"eau": 10})
    with pytest.raises(ValueError):
        check_mass_balance([s], [s], rel_tol=-1e-5)


def test_process_all_stage_and_global_balances():
    sim = simulate_process()
    assert "global" in sim["balances"]
    assert "drying" in sim["balances"]
    for stage, balance in sim["balances"].items():
        assert balance["is_balanced"] is True, f"Bilan déséquilibré : {stage}"
        for comp, err in balance["component_errors_kg_h"].items():
            assert math.isclose(err, 0.0, abs_tol=1e-9), f"{stage}.{comp} err={err}"


def test_process_balances_without_drying():
    sim = simulate_process({"include_drying": False})
    assert sim["balances"]["global"]["is_balanced"] is True
    assert sim["balances"]["crystallization"]["is_balanced"] is True

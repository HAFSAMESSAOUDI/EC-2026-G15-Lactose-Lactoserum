import math
import pytest

from Python.models.scenarios import (
    DEFAULT_PARAMETERS,
    create_scenario,
    validate_parameters,
)
from Python.models.sol_liq_eq import (
    EXPERIMENTAL_SOLUBILITY_DATA,
    WATER_OF_CRYSTALLIZATION_RATIO,
    calculate_absolute_supersaturation,
    calculate_cake_separation,
    calculate_crystallization_yield,
    calculate_crystallized_lactose,
    calculate_multistage_crystallization,
    calculate_mutarotation_ratio,
    calculate_saturation_ratio,
    calculate_solubility,
    calculate_supersaturation,
    classify_solution_state,
    get_stable_solid_form,
)
from Python.models.solver import simulate_process
from Python.models.thermodynamics import (
    calculate_boiling_point_elevation,
    calculate_component_cp,
    calculate_crystallization_heat,
    calculate_evaporation_energy,
    calculate_latent_heat_water,
    calculate_mixture_cp,
    calculate_sensible_heat,
    calculate_water_saturation_pressure,
    calculate_water_saturation_temperature,
)


# ---------------------------------------------------------------------------
# Équilibre solide-liquide et solubilité documentée (McLeod, 2007)
# ---------------------------------------------------------------------------

def test_solubility_positive_and_monotonic():
    temps = [0.0, 10.0, 12.0, 15.0, 20.0, 30.0, 45.0, 60.0, 80.0, 93.5]
    values = [calculate_solubility(t) for t in temps]
    assert all(v > 0.0 for v in values)
    assert all(values[i] < values[i + 1] for i in range(len(values) - 1))


def test_solubility_matches_literature_data():
    """Vérifie la corrélation de McLeod (2007) face aux données expérimentales classiques."""
    for temp, exp_sol in EXPERIMENTAL_SOLUBILITY_DATA.items():
        calc_sol = calculate_solubility(temp)
        # Tolérance 10 % à 0 °C (extrême du domaine), < 4 % entre 15 et 60 °C
        rel_tol = 0.10 if temp == 0.0 else 0.04
        assert calc_sol == pytest.approx(exp_sol, rel=rel_tol)


def test_solubility_key_temperatures():
    assert calculate_solubility(12.0) == pytest.approx(0.1528, rel=1e-3)
    assert calculate_solubility(15.0) == pytest.approx(0.1662, rel=1e-3)
    assert calculate_solubility(20.0) == pytest.approx(0.1912, rel=1e-3)
    assert calculate_solubility(45.0) == pytest.approx(0.3853, rel=1e-3)


def test_solubility_anomers_and_monohydrate_forms():
    s_tot = calculate_solubility(20.0, form="total")
    s_alpha = calculate_solubility(20.0, form="alpha")
    s_beta = calculate_solubility(20.0, form="beta")
    s_mono = calculate_solubility(20.0, form="monohydrate")
    km = calculate_mutarotation_ratio(20.0)

    assert s_alpha + s_beta == pytest.approx(s_tot, rel=1e-12)
    assert s_beta / s_alpha == pytest.approx(km, rel=1e-12)
    assert km == pytest.approx(1.586, rel=1e-3)
    assert s_mono > s_tot


def test_solid_form_transition_at_93_5():
    assert get_stable_solid_form(15.0) == "alpha_monohydrate"
    assert get_stable_solid_form(93.4) == "alpha_monohydrate"
    assert get_stable_solid_form(93.5) == "beta_anhydrous"
    assert get_stable_solid_form(100.0) == "beta_anhydrous"


def test_solubility_rejects_invalid_inputs():
    with pytest.raises(ValueError):
        calculate_solubility(-1.0)
    with pytest.raises(ValueError):
        calculate_solubility(95.0)  # au-dessus du domaine α-monohydraté
    with pytest.raises(ValueError):
        calculate_solubility(float("nan"))
    with pytest.raises(TypeError):
        calculate_solubility(True)
    with pytest.raises(ValueError):
        calculate_solubility(20.0, form="gamma")


# ---------------------------------------------------------------------------
# Saturation et sursaturation
# ---------------------------------------------------------------------------

def test_saturation_ratio_and_supersaturation():
    s_12 = calculate_solubility(12.0)
    ratio = calculate_saturation_ratio(lactose_mass=20.0, water_mass=100.0, temperature=12.0)
    sigma = calculate_supersaturation(lactose_mass=20.0, water_mass=100.0, temperature=12.0)
    delta_c = calculate_absolute_supersaturation(
        lactose_mass=20.0, water_mass=100.0, temperature=12.0
    )

    assert ratio == pytest.approx(0.20 / s_12, rel=1e-9)
    assert sigma == pytest.approx(ratio - 1.0, rel=1e-9)
    assert delta_c == pytest.approx(0.20 - s_12, rel=1e-9)
    assert classify_solution_state(ratio) == "sursaturée"
    assert classify_solution_state(1.0) == "saturée"
    assert classify_solution_state(0.5) == "sous-saturée"


# ---------------------------------------------------------------------------
# Cristallisation monohydratée, séparation gâteau/liqueur mère, rendement
# ---------------------------------------------------------------------------

def test_crystallized_lactose_hydration_balance():
    lactose_0 = 43.0
    water_0 = 34.8
    temp = 15.0

    result = calculate_crystallized_lactose(
        lactose_mass=lactose_0,
        water_mass=water_0,
        temperature=temp,
        account_for_hydration=True,
    )

    # Conservation exacte du lactose et de l'eau (libre + cristallisation)
    assert result["crystallized_lactose_kg"] + result["dissolved_lactose_kg"] == pytest.approx(
        lactose_0
    )
    assert result["water_of_crystallization_kg"] + result["free_water_kg"] == pytest.approx(
        water_0
    )
    assert result["water_of_crystallization_kg"] == pytest.approx(
        result["crystallized_lactose_kg"] * WATER_OF_CRYSTALLIZATION_RATIO
    )
    assert result["crystallized_monohydrate_kg"] == pytest.approx(
        result["crystallized_lactose_kg"] + result["water_of_crystallization_kg"]
    )
    # La phase liquide restante est exactement saturée
    assert result["dissolved_lactose_kg"] / result["free_water_kg"] == pytest.approx(
        result["solubility_kg_per_kg_water"], rel=1e-9
    )


def test_hydration_increases_crystal_yield_slightly():
    r_hyd = calculate_crystallized_lactose(43.0, 34.8, 15.0, account_for_hydration=True)
    r_no_hyd = calculate_crystallized_lactose(43.0, 34.8, 15.0, account_for_hydration=False)
    assert r_hyd["crystallized_lactose_kg"] > r_no_hyd["crystallized_lactose_kg"]
    assert r_no_hyd["water_of_crystallization_kg"] == 0.0


def test_undersaturated_solution_no_crystallization():
    result = calculate_crystallized_lactose(10.0, 100.0, 25.0)
    assert result["crystallized_lactose_kg"] == 0.0
    assert result["water_of_crystallization_kg"] == 0.0
    assert result["dissolved_lactose_kg"] == pytest.approx(10.0)
    assert result["solution_state"] == "sous-saturée"


def test_zero_water_edge_case():
    dry = calculate_crystallized_lactose(10.0, 0.0, 15.0)
    assert dry["crystallized_lactose_kg"] == pytest.approx(10.0)
    assert dry["dissolved_lactose_kg"] == 0.0
    assert math.isinf(dry["saturation_ratio"])

    empty = calculate_crystallized_lactose(0.0, 0.0, 15.0)
    assert empty["crystallized_lactose_kg"] == 0.0
    assert empty["saturation_ratio"] == 0.0


def test_multistage_matches_final_equilibrium():
    multi = calculate_multistage_crystallization(43.0, 34.8, [45.0, 30.0, 15.0])
    single = calculate_crystallized_lactose(43.0, 34.8, 15.0)

    assert len(multi["stages"]) == 3
    assert multi["final"]["crystallized_lactose_kg"] == pytest.approx(
        single["crystallized_lactose_kg"], rel=1e-9
    )
    assert multi["final"]["dissolved_lactose_kg"] == pytest.approx(
        single["dissolved_lactose_kg"], rel=1e-9
    )
    assert multi["final"]["water_of_crystallization_kg"] == pytest.approx(
        single["water_of_crystallization_kg"], rel=1e-9
    )


def test_cake_separation_includes_impurities_and_free_water():
    cryst = calculate_crystallized_lactose(43.0, 34.8, 15.0)
    sep = calculate_cake_separation(
        cryst_result=cryst,
        protein_mass=0.2,
        mineral_mass=9.0,
        mother_liquor_retention=0.05,
    )

    assert sep["cake"]["proteines"] == pytest.approx(0.01)
    assert sep["mother_liquor"]["proteines"] == pytest.approx(0.19)
    assert sep["cake"]["mineraux"] == pytest.approx(0.45)
    assert sep["mother_liquor"]["mineraux"] == pytest.approx(8.55)
    # Le produit sec n'est pas supposé pur à 100 %
    assert sep["metrics"]["crystal_purity_dry_percent"] < 100.0
    assert sep["metrics"]["lactose_purity_dry_percent"] < 100.0
    # L'eau du gâteau humide = eau de cristallisation + 5 % eau libre
    assert sep["cake"]["eau"] == pytest.approx(
        cryst["water_of_crystallization_kg"] + 0.05 * cryst["free_water_kg"]
    )


def test_crystallization_yield_bounds():
    assert calculate_crystallization_yield(43.0, 37.07) == pytest.approx(86.2093, rel=1e-4)
    assert calculate_crystallization_yield(43.0, 0.0) == 0.0
    assert calculate_crystallization_yield(43.0, 43.0) == 100.0

    with pytest.raises(ValueError):
        calculate_crystallization_yield(43.0, 44.0)  # > 100 % interdit
    with pytest.raises(ValueError):
        calculate_crystallization_yield(0.0, 0.0)
    with pytest.raises(ValueError):
        calculate_crystallization_yield(43.0, -1.0)


# ---------------------------------------------------------------------------
# Thermodynamique
# ---------------------------------------------------------------------------

def test_water_saturation_and_latent_heat():
    assert calculate_water_saturation_temperature(101.325) == pytest.approx(100.0, abs=0.1)
    assert calculate_water_saturation_temperature(30.0) == pytest.approx(69.18, abs=0.2)
    assert calculate_water_saturation_pressure(100.0) == pytest.approx(101.325, rel=0.01)
    assert calculate_latent_heat_water(100.0) == pytest.approx(2256.4, abs=1.0)
    assert calculate_latent_heat_water(69.18) == pytest.approx(2335.3, abs=2.0)

    with pytest.raises(ValueError):
        calculate_water_saturation_temperature(0.1)
    with pytest.raises(ValueError):
        calculate_latent_heat_water(120.0)


def test_cp_and_evaporation_energy():
    assert calculate_component_cp("eau", 20.0) == pytest.approx(4.18, abs=0.02)
    comp = {"eau": 0.80, "lactose": 0.165, "proteines": 0.001, "mineraux": 0.034}
    cp_const = calculate_mixture_cp(comp)
    cp_temp = calculate_mixture_cp(comp, temperature_C=50.5)
    assert 3.4 < cp_const < 3.9
    assert 3.5 < cp_temp < 3.9

    # Chauffage positif, refroidissement négatif
    assert calculate_sensible_heat(100.0, 4.18, 20.0, 60.0) > 0.0
    assert calculate_sensible_heat(100.0, 4.18, 60.0, 20.0) < 0.0
    assert calculate_evaporation_energy(174.0, pressure_kpa=30.0) == pytest.approx(
        112.85, rel=0.01
    )
    assert calculate_crystallization_heat(39.5) < 0.0


def test_boiling_point_elevation_increases_with_concentration():
    dilute = calculate_boiling_point_elevation(4.3, 93.8, mineral_mass=0.9)
    conc = calculate_boiling_point_elevation(43.0, 34.8, mineral_mass=9.0)
    assert conc["bpe_lactose_C"] > dilute["bpe_lactose_C"]
    assert conc["bpe_lactose_C"] == pytest.approx(1.85, abs=0.05)


# ---------------------------------------------------------------------------
# Scénarios et validation des paramètres
# ---------------------------------------------------------------------------

def test_scenario_validation_rejects_invalid_parameters():
    with pytest.raises(ValueError):
        create_scenario("BAD", {"feed_flow": -100})
    with pytest.raises(ValueError):
        create_scenario("BAD", {"ro_dry_matter": 1.2})
    with pytest.raises(ValueError):
        create_scenario("BAD", {"evap_dry_matter": 1.0})
    with pytest.raises(ValueError):
        create_scenario("BAD", {"evap_pressure": 0.0})
    with pytest.raises(ValueError):
        create_scenario("BAD", {"crystallization_temperatures": [15.0, 30.0, 45.0]})
    with pytest.raises(ValueError):
        create_scenario("BAD", {"crystallization_temperatures": [95.0, 30.0, 15.0]})
    with pytest.raises(ValueError):
        create_scenario("BAD", {"cake_water_retention": 1.5})
    with pytest.raises(ValueError):
        create_scenario("BAD", {"unknown_param": 42})
    with pytest.raises(TypeError):
        create_scenario("BAD", {"feed_flow": True})


def test_validate_default_parameters():
    assert validate_parameters(DEFAULT_PARAMETERS) is True


# ---------------------------------------------------------------------------
# Simulation globale et cohérence procédés
# ---------------------------------------------------------------------------

def test_global_simulation():
    result = simulate_process()
    r = result["results"]

    assert r["feed_flow_kg_h"] == pytest.approx(1000.0)
    assert r["ro_dry_matter_percent"] == pytest.approx(20.0, abs=0.01)
    assert r["ro_water_removal_percent"] == pytest.approx(77.74, abs=0.01)
    assert r["evaporated_water_kg_h"] == pytest.approx(174.0, abs=0.05)
    assert r["concentrate_dry_matter_percent"] == pytest.approx(60.0, abs=0.01)
    assert r["evaporation_energy_kW"] == pytest.approx(123.7, abs=1.0)
    assert 0.0 < r["crystallization_yield_percent"] <= 100.0
    assert r["crystal_purity_dry_percent"] < 100.0
    assert r["is_boiling_feasible"] is True
    assert len(result["crystallization_stages"]) == 3


def test_ro_mode_parameter_is_actually_used():
    sim_20 = simulate_process({"ro_mode": "target_dry_matter", "ro_dry_matter": 0.20})
    sim_25 = simulate_process({"ro_mode": "target_dry_matter", "ro_dry_matter": 0.25})
    assert sim_25["results"]["ro_water_removed_kg_h"] > sim_20["results"]["ro_water_removed_kg_h"]
    assert sim_25["results"]["ro_dry_matter_percent"] == pytest.approx(25.0, abs=1e-6)
    assert sim_25["results"]["evaporated_water_kg_h"] < sim_20["results"]["evaporated_water_kg_h"]


def test_ro_disabled_increases_evaporation_duty():
    sim_on = simulate_process({"ro_enabled": True})
    sim_off = simulate_process({"ro_enabled": False})
    assert sim_off["results"]["ro_water_removed_kg_h"] == 0.0
    assert sim_off["results"]["evaporated_water_kg_h"] > sim_on["results"]["evaporated_water_kg_h"]
    assert sim_off["results"]["evaporation_energy_kW"] > sim_on["results"]["evaporation_energy_kW"]
    assert sim_off["balances"]["global"]["is_balanced"] is True


def test_impossible_target_dry_matter_raises():
    with pytest.raises(ValueError):
        simulate_process({"ro_dry_matter": 0.20, "evap_dry_matter": 0.10})
    with pytest.raises(ValueError):
        simulate_process({"ro_mode": "target_dry_matter", "ro_dry_matter": 0.02})


def test_boiling_warning_when_temp_below_saturation():
    sim = simulate_process({"evap_pressure": 101.325, "evap_temperature": 71.0})
    assert sim["results"]["is_boiling_feasible"] is False
    assert len(sim["warnings"]) >= 1


def test_global_balances():
    result = simulate_process()
    for balance in result["balances"].values():
        assert balance["is_balanced"] is True

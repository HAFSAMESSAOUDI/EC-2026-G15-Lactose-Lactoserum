"""Contrôle des unités, des grandeurs finies et des limites physiques."""

import math

from Python.models.balances import COMPONENTS
from Python.models.sol_liq_eq import ALPHA_BETA_TRANSITION_TEMP_C
from Python.models.solver import simulate_process


def verify_units_and_limits(parameters=None):
    """Vérifie la cohérence physique de l'ensemble des résultats simulés."""
    simulation = simulate_process(parameters)

    results = simulation["results"]
    streams = simulation["streams"]

    checks = {
        "debit_alimentation_positif": (
            math.isfinite(results["feed_flow_kg_h"]) and results["feed_flow_kg_h"] > 0.0
        ),
        "eau_evaporee_positive": (
            math.isfinite(results["evaporated_water_kg_h"])
            and results["evaporated_water_kg_h"] >= 0.0
        ),
        "fraction_ro_valide": 0.0 <= results["ro_water_removal_percent"] < 100.0,
        "matiere_seche_ro_valide": 0.0 < results["ro_dry_matter_percent"] < 100.0,
        "matiere_seche_concentre_valide": (
            0.0 < results["concentrate_dry_matter_percent"] < 100.0
        ),
        "lactose_cristallise_positif": (
            math.isfinite(results["crystallized_lactose_kg_h"])
            and results["crystallized_lactose_kg_h"] >= 0.0
        ),
        "eau_cristallisation_positive": (
            math.isfinite(results["water_of_crystallization_kg_h"])
            and results["water_of_crystallization_kg_h"] >= 0.0
        ),
        "monohydrate_coherent": (
            results["crystallized_monohydrate_kg_h"]
            >= results["crystallized_lactose_kg_h"]
        ),
        "rendement_cristallisation_valide": (
            0.0 <= results["crystallization_yield_percent"] <= 100.0
        ),
        "recuperation_gateau_valide": (
            0.0 <= results["cake_lactose_recovery_percent"] <= 100.0
        ),
        "purete_cristaux_valide": (
            0.0 <= results["crystal_purity_dry_percent"] <= 100.0
        ),
        "purete_lactose_valide": (
            0.0 <= results["lactose_purity_dry_percent"] <= 100.0
        ),
        "humidite_gateau_valide": (
            0.0 <= results["wet_cake_moisture_percent"] <= 100.0
        ),
        "energie_evaporation_finie": math.isfinite(results["evaporation_energy_kW"]),
        "energie_vaporisation_positive": (
            math.isfinite(results["vaporization_energy_kW"])
            and results["vaporization_energy_kW"] >= 0.0
        ),
        "chaleur_latente_physique": (
            2200.0 <= results["latent_heat_kJ_kg"] <= 2550.0
        ),
        "chaleur_cristallisation_exothermique": (
            results["crystallization_heat_kW"] <= 0.0
        ),
        "ebe_lactose_positive": results["boiling_point_elevation_lactose_C"] >= 0.0,
        "ebullition_realisable": bool(results["is_boiling_feasible"]),
        "solubilite_positive": (
            math.isfinite(results["solubility_kg_kg"])
            and results["solubility_kg_kg"] > 0.0
        ),
        "temperature_finale_valide": (
            0.0 <= results["final_temperature_C"] <= ALPHA_BETA_TRANSITION_TEMP_C
        ),
        "debits_des_courants_positifs_et_finis": all(
            stream.total_flow >= 0.0
            and math.isfinite(stream.total_flow)
            and all(
                stream.flows[c] >= 0.0 and math.isfinite(stream.flows[c])
                for c in COMPONENTS
            )
            for stream in streams.values()
        ),
        "fractions_massiques_normalisees": all(
            stream.total_flow == 0.0
            or math.isclose(
                sum(stream.mass_fractions.values()), 1.0, rel_tol=1e-9, abs_tol=1e-9
            )
            for stream in streams.values()
        ),
    }

    return {
        "all_checks_passed": all(checks.values()),
        "checks": checks,
        "warnings": simulation["warnings"],
    }


if __name__ == "__main__":
    verification = verify_units_and_limits()

    print("\nVERIFICATION DES UNITES ET LIMITES")
    print("==================================")

    for name, passed in verification["checks"].items():
        print(f"{name:42s}: {'OK' if passed else 'ERREUR'}")

    if verification["warnings"]:
        print("\nAvertissements :")
        for w in verification["warnings"]:
            print(f"  - {w}")

    print("\nTous les contrôles sont valides :", verification["all_checks_passed"])

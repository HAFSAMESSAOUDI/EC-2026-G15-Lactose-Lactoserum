"""Vérification automatique des bilans matière globaux et par composant."""

from Python.models.balances import COMPONENTS
from Python.models.solver import simulate_process


def verify_all_balances(parameters=None):
    """Vérifie la conservation de la masse sur chaque opération et globalement."""
    simulation = simulate_process(parameters)

    results = {}

    for stage, balance in simulation["balances"].items():
        results[stage] = {
            "balanced": balance["is_balanced"],
            "inlet_kg_h": balance["inlet_kg_h"],
            "outlet_kg_h": balance["outlet_kg_h"],
            "error_kg_h": balance["error_kg_h"],
            "relative_error_percent": balance["relative_error_percent"],
            "component_errors_kg_h": balance["component_errors_kg_h"],
            "component_relative_errors_percent": balance[
                "component_relative_errors_percent"
            ],
        }

    return {
        "all_balanced": all(result["balanced"] for result in results.values()),
        "details": results,
    }


if __name__ == "__main__":
    verification = verify_all_balances()

    print("\nVERIFICATION DES BILANS MATIERE")
    print("================================")

    for stage, result in verification["details"].items():
        status = "OK" if result["balanced"] else "ERREUR"
        print(
            f"\n{stage}: {status} | Entrée = {result['inlet_kg_h']:.4f} kg/h | "
            f"Sortie = {result['outlet_kg_h']:.4f} kg/h | "
            f"Erreur = {result['error_kg_h']:.6e} kg/h"
        )
        for comp in COMPONENTS:
            err = result["component_errors_kg_h"][comp]
            print(f"  - {comp:10s}: erreur = {err:.6e} kg/h")

    print("\nTous les bilans sont équilibrés :", verification["all_balanced"])

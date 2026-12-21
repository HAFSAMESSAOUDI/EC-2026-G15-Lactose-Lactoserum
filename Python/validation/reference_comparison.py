"""Comparaison des résultats du modèle avec les données de référence du projet."""

from Python.models.solver import simulate_process


REFERENCE_SCALARS = {
    "ro_water_removal_percent": 77.74,
    "ro_dry_matter_percent": 20.0,
    "concentrate_dry_matter_percent": 60.0,
    "evaporated_water_kg_h": 174.0,
    "evaporation_energy_kW": 123.5,
    "solubility_kg_kg": 0.19,
    "crystallization_yield_percent": 85.5,
    "cake_lactose_kg_h": 37.07,
    "dry_product_kg_h": 39.5,
}

REFERENCE_STREAMS = {
    "concentrate": {
        "eau": 34.8,
        "lactose": 43.0,
        "proteines": 0.2,
        "mineraux": 9.0,
    },
    "cake": {
        "eau": 3.6,
        "lactose": 37.07,
        "proteines": 0.01,
        "mineraux": 0.45,
    },
    "mother_liquor": {
        "eau": 31.2,
        "lactose": 5.93,
        "proteines": 0.19,
        "mineraux": 8.55,
    },
}


def _relative_error_percent(calculated, reference):
    if reference == 0:
        return 0.0 if calculated == 0 else 100.0
    return abs(calculated - reference) / abs(reference) * 100.0


def compare_with_reference(parameters=None, tolerance_percent=5.0):
    """
    Compare les résultats calculés aux données de référence du document projet.

    Remarque scientifique :
    La priorité est la cohérence physique. Les écarts sur la solubilité,
    la cristallisation et la liqueur mère proviennent notamment du fait que
    le document de référence retient S = 0.19 kg/kg eau (alors que la
    corrélation de McLeod 2007 donne S(15 °C) = 0.1662 kg/kg et
    S(12 °C) = 0.1528 kg/kg en eau pure).
    """
    simulation = simulate_process(parameters)
    calculated = simulation["results"]
    streams = simulation["streams"]

    scalar_comparison = {}
    for key, reference_value in REFERENCE_SCALARS.items():
        calculated_value = calculated[key]
        error = _relative_error_percent(calculated_value, reference_value)
        scalar_comparison[key] = {
            "calculated": calculated_value,
            "reference": reference_value,
            "error_percent": error,
            "within_tolerance": error <= tolerance_percent,
        }

    stream_comparison = {}
    for stream_name, ref_flows in REFERENCE_STREAMS.items():
        stream = streams[stream_name]
        stream_comparison[stream_name] = {}
        for comp, ref_val in ref_flows.items():
            calc_val = stream.flows[comp]
            error = _relative_error_percent(calc_val, ref_val)
            stream_comparison[stream_name][comp] = {
                "calculated": calc_val,
                "reference": ref_val,
                "error_percent": error,
                "within_tolerance": error <= tolerance_percent,
            }

    all_within = all(item["within_tolerance"] for item in scalar_comparison.values())

    return {
        "tolerance_percent": tolerance_percent,
        "all_within_tolerance": all_within,
        "comparison": scalar_comparison,
        "stream_comparison": stream_comparison,
    }


if __name__ == "__main__":
    results = compare_with_reference(tolerance_percent=5.0)

    print("\nCOMPARAISON AVEC LES DONNEES DE REFERENCE")
    print("=========================================")
    print(f"Tolérance indicative : {results['tolerance_percent']:.1f} %\n")

    print(f"{'Grandeur':34s} | {'Calculé':>10s} | {'Référence':>10s} | {'Écart %':>8s} | Statut")
    print("-" * 82)
    for name, item in results["comparison"].items():
        status = "OK" if item["within_tolerance"] else "ÉCART"
        print(
            f"{name:34s} | {item['calculated']:10.3f} | {item['reference']:10.3f} | "
            f"{item['error_percent']:7.2f}% | {status}"
        )

    print("\nCOMPARAISON DES COURANTS (kg/h)")
    print("-------------------------------")
    for stream_name, comps in results["stream_comparison"].items():
        print(f"\n[{stream_name}]")
        for comp, item in comps.items():
            status = "OK" if item["within_tolerance"] else "ÉCART"
            print(
                f"  {comp:10s} : calculé = {item['calculated']:7.3f} | "
                f"réf = {item['reference']:7.3f} | écart = {item['error_percent']:6.2f}% | {status}"
            )

    print(
        "\nToutes les grandeurs scalaires dans la tolérance :",
        results["all_within_tolerance"],
    )

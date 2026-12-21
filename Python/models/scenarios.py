"""
Gestion et validation des paramètres et des scénarios du procédé lactose.
"""

from copy import deepcopy
import math

from Python.models.balances import COMPONENTS
from Python.models.sol_liq_eq import ALPHA_BETA_TRANSITION_TEMP_C, MIN_VALID_TEMP_C
from Python.models.thermodynamics import (
    MAX_VALID_PRESSURE_KPA,
    MIN_VALID_PRESSURE_KPA,
)


DEFAULT_PARAMETERS = {
    "feed_flow": 1000.0,  # kg/h
    "feed_composition": {
        "eau": 0.938,
        "lactose": 0.043,
        "proteines": 0.010,
        "mineraux": 0.009,
    },
    "feed_temperature": 30.0,  # °C
    "feed_pressure": 101.325,  # kPa

    "uf_protein_retention": 0.98,  # fraction retenue (0–1)

    "ro_enabled": True,
    "ro_mode": "target_dry_matter",  # 'target_dry_matter' ou 'water_removal'
    "ro_dry_matter": 0.20,  # fraction massique MS cible (si ro_mode='target_dry_matter')
    "ro_water_removal_fraction": 0.7774,  # fraction d'eau retirée (si ro_mode='water_removal')

    "evap_dry_matter": 0.60,  # fraction massique MS cible en sortie évaporateur
    "evap_temperature": 71.0,  # °C
    "evap_pressure": 30.0,  # kPa absolus

    "crystallization_temperatures": [45.0, 30.0, 15.0],  # °C (paliers décroissants)
    "crystallization_time": 6.0,  # h (paramètre opératoire informatif)
    "agitation_speed": 100.0,  # rpm (paramètre opératoire informatif)

    # Fraction de la liqueur mère retenue dans le gâteau humide après séparation
    "cake_water_retention": 0.05,

    # Options de modélisation physique
    "include_drying": True,  # séchage de l'eau libre entraînée (hors eau de cristallisation)
    "use_temp_dependent_cp": True,  # Choi & Okos (1986) vs Cp constantes de référence
    "account_for_hydration": True,  # stœchiométrie α-lactose monohydraté
}


def _check_finite_real(value, name: str) -> float:
    """Vérifie qu'un paramètre numérique est un réel fini (rejette bool, NaN, inf)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{name} doit être un nombre réel : {value!r}")

    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError(f"{name} doit être fini : {numeric!r}")

    return numeric


def create_scenario(name, parameters=None):
    """Crée un scénario validé à partir des paramètres par défaut."""
    scenario_parameters = deepcopy(DEFAULT_PARAMETERS)

    if parameters is not None:
        if not isinstance(parameters, dict):
            raise TypeError("parameters doit être un dictionnaire.")
        scenario_parameters.update(deepcopy(parameters))

    validate_parameters(scenario_parameters)

    return {
        "name": name,
        "parameters": scenario_parameters,
    }


def validate_parameters(parameters):
    """Vérifie la complétude, les types et les bornes physiques des paramètres."""
    if not isinstance(parameters, dict):
        raise TypeError("parameters doit être un dictionnaire.")

    unknown_keys = set(parameters) - set(DEFAULT_PARAMETERS)
    if unknown_keys:
        raise ValueError(f"Paramètres inconnus : {sorted(unknown_keys)}")

    missing_keys = set(DEFAULT_PARAMETERS) - set(parameters)
    if missing_keys:
        raise ValueError(f"Paramètres manquants : {sorted(missing_keys)}")

    # Paramètres strictement positifs
    strictly_positive = (
        "feed_flow",
        "feed_pressure",
        "ro_dry_matter",
        "evap_dry_matter",
        "evap_temperature",
        "evap_pressure",
        "crystallization_time",
        "agitation_speed",
    )
    for key in strictly_positive:
        val = _check_finite_real(parameters[key], key)
        if val <= 0.0:
            raise ValueError(f"{key} doit être strictement positif : {val}.")

    # Booléens
    for bool_key in (
        "ro_enabled",
        "include_drying",
        "use_temp_dependent_cp",
        "account_for_hydration",
    ):
        if not isinstance(parameters[bool_key], bool):
            raise TypeError(f"{bool_key} doit être un booléen.")

    # Composition de l'alimentation
    composition = parameters["feed_composition"]
    if not isinstance(composition, dict):
        raise TypeError("feed_composition doit être un dictionnaire.")
    unknown_comp = set(composition) - set(COMPONENTS)
    if unknown_comp:
        raise ValueError(f"Composants inconnus dans feed_composition : {sorted(unknown_comp)}")

    comp_sum = 0.0
    for comp in COMPONENTS:
        frac = _check_finite_real(composition.get(comp, 0.0), f"feed_composition[{comp}]")
        if frac < 0.0:
            raise ValueError(f"Fraction négative pour {comp} : {frac}.")
        comp_sum += frac

    if not math.isclose(comp_sum, 1.0, rel_tol=1e-6, abs_tol=1e-6):
        raise ValueError(
            f"La somme de feed_composition doit valoir 1.0 (actuel : {comp_sum:.6f})."
        )
    if composition.get("eau", 0.0) <= 0.0:
        raise ValueError("La fraction massique d'eau de l'alimentation doit être > 0.")

    # Températures et pressions
    feed_temp = _check_finite_real(parameters["feed_temperature"], "feed_temperature")
    if not 0.0 <= feed_temp <= 100.0:
        raise ValueError(
            f"feed_temperature doit être comprise entre 0 et 100 °C : {feed_temp}."
        )

    feed_pressure = float(parameters["feed_pressure"])
    if feed_pressure > 1013.25:
        raise ValueError(
            f"feed_pressure dépasse la limite du modèle (1013.25 kPa) : {feed_pressure}."
        )

    evap_temp = float(parameters["evap_temperature"])
    if evap_temp > 100.0:
        raise ValueError(
            f"evap_temperature doit être comprise entre 0 et 100 °C : {evap_temp}."
        )

    evap_pressure = float(parameters["evap_pressure"])
    if not MIN_VALID_PRESSURE_KPA <= evap_pressure <= MAX_VALID_PRESSURE_KPA:
        raise ValueError(
            f"evap_pressure hors domaine valide ({MIN_VALID_PRESSURE_KPA}–{MAX_VALID_PRESSURE_KPA} kPa) : "
            f"{evap_pressure}."
        )

    # Ultrafiltration
    uf_ret = _check_finite_real(parameters["uf_protein_retention"], "uf_protein_retention")
    if not 0.0 <= uf_ret <= 1.0:
        raise ValueError("uf_protein_retention doit être comprise entre 0 et 1.")

    # Osmose inverse
    if parameters["ro_mode"] not in ("target_dry_matter", "water_removal"):
        raise ValueError(
            f"ro_mode invalide : {parameters['ro_mode']!r}. "
            "Valeurs acceptées : 'target_dry_matter', 'water_removal'."
        )

    if parameters["ro_dry_matter"] >= 1.0:
        raise ValueError("La matière sèche RO doit être strictement comprise entre 0 et 1.")

    ro_removal = _check_finite_real(
        parameters["ro_water_removal_fraction"], "ro_water_removal_fraction"
    )
    if not 0.0 <= ro_removal < 1.0:
        raise ValueError(
            "ro_water_removal_fraction doit être comprise dans [0, 1)."
        )

    # Évaporation
    if parameters["evap_dry_matter"] >= 1.0:
        raise ValueError("La matière sèche à l'évaporateur doit être strictement inférieure à 1.")

    # Cristallisation
    temperatures = parameters["crystallization_temperatures"]
    if not isinstance(temperatures, (list, tuple)) or len(temperatures) == 0:
        raise ValueError("Il faut au moins une température de cristallisation.")

    validated_temps = [
        _check_finite_real(t, "crystallization_temperatures") for t in temperatures
    ]
    if any(
        t < MIN_VALID_TEMP_C or t > ALPHA_BETA_TRANSITION_TEMP_C
        for t in validated_temps
    ):
        raise ValueError(
            f"Les températures de cristallisation doivent être comprises entre "
            f"{MIN_VALID_TEMP_C} et {ALPHA_BETA_TRANSITION_TEMP_C} °C "
            "(domaine de l'α-lactose monohydraté)."
        )

    if any(
        validated_temps[i] <= validated_temps[i + 1]
        for i in range(len(validated_temps) - 1)
    ):
        raise ValueError("Les températures de cristallisation doivent être strictement décroissantes.")

    # Rétention de liqueur mère dans le gâteau
    retention = _check_finite_real(
        parameters["cake_water_retention"], "cake_water_retention"
    )
    if not 0.0 <= retention <= 1.0:
        raise ValueError("cake_water_retention doit être comprise entre 0 et 1.")

    return True


def update_scenario(scenario, updates):
    """Modifie les paramètres d'un scénario en retournant une nouvelle copie validée."""
    if not isinstance(updates, dict):
        raise TypeError("updates doit être un dictionnaire.")

    new_scenario = deepcopy(scenario)
    new_scenario["parameters"].update(deepcopy(updates))

    validate_parameters(new_scenario["parameters"])

    return new_scenario


def compare_scenarios(scenarios):
    """Compare les paramètres de plusieurs scénarios."""
    comparison = []

    for scenario in scenarios:
        row = {
            "name": scenario["name"],
            **deepcopy(scenario["parameters"]),
        }
        comparison.append(row)

    return comparison


def duplicate_scenario(scenario, new_name):
    """Duplique un scénario sous un nouveau nom."""
    return {
        "name": new_name,
        "parameters": deepcopy(scenario["parameters"]),
    }

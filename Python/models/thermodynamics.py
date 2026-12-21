"""
Propriétés thermodynamiques utilisées dans le procédé
de concentration sous vide et de cristallisation du lactose.

Sources documentées :
- Chaleur latente de vaporisation de l'eau h_fg(T) : ajustement quadratique
  sur les tables vapeur IAPWS-IF97 (0 à 100 °C, erreur max < 0.5 kJ/kg).
- Pression de vapeur saturante de l'eau P_sat(T) : équation d'Antoine (NIST,
  domaine 1 à 100 °C).
- Capacités thermiques massiques dépendantes de la température : corrélations
  de Choi & Okos (1986) pour les matrices alimentaires aqueuses.
- Chaleur de cristallisation de l'α-lactose monohydraté : ≈ -43.1 kJ/kg cristal
  (exothermique, littérature génie des procédés laitiers).
- Élévation du point d'ébullition (EPE/BPE) : loi ébullioscopique idéale
  (Kb = 0.512 K·kg/mol pour l'eau) pour le lactose, avec estimation indicative
  séparée de la contribution des sels minéraux.

Limites explicites :
- La loi ébullioscopique idéale sous-estime/approxime les effets non idéaux à
  forte concentration (> 50 % MS) et l'effet de la pression réduite.
- Les pertes thermiques de l'évaporateur et l'énergie mécanique des pompes /
  agitation / centrifugation ne sont pas incluses.
"""

import math
from typing import Dict, Optional


# Capacités thermiques massiques de référence constantes (kJ/(kg·K))
# Conservées pour comparaison et compatibilité (20–25 °C)
CP_WATER = 4.18
CP_LACTOSE = 1.25  # lactose solide cristallin anhydre à 25 °C
CP_LACTOSE_DISSOLVED_REF = 1.60  # ordre de grandeur en phase aqueuse (50 °C)
CP_PROTEIN = 1.70
CP_MINERALS = 0.80

# Chaleur latente de vaporisation de référence de l'eau à 30 kPa / 69.1 °C (kJ/kg)
# Utilisée comme référence ; les fonctions calculent h_fg(T) dynamiquement.
LATENT_HEAT_WATER = 2335.3

# Enthalpie massique de cristallisation de l'α-lactose monohydraté (kJ/kg cristal)
# Convention thermodynamique : signe négatif = réaction exothermique.
HEAT_OF_CRYSTALLIZATION_ALPHA_MONO = -43.1

# Constantes physiques
WATER_EBULLIOSCOPIC_CONSTANT = 0.512  # K·kg/mol
MOLAR_MASS_LACTOSE_ANHYDROUS_KG = 0.34230  # kg/mol
REFERENCE_TEMPERATURE = 20.0  # °C

# Constantes d'Antoine pour l'eau (NIST, T en °C, P en mmHg, 1–100 °C)
_ANTOINE_A = 8.07131
_ANTOINE_B = 1730.63
_ANTOINE_C = 233.426
_MMHG_TO_KPA = 101.325 / 760.0

# Coefficients du polynôme quadratique h_fg(T) [kJ/kg], ajusté sur IAPWS-IF97 (0–100 °C)
_HFG_C2 = -1.32918076e-3
_HFG_C1 = -2.30319463
_HFG_C0 = 2500.45584

# Domaine de validité de la corrélation d'Antoine pour l'eau liquide
MIN_VALID_TEMP_C = 0.0
MAX_VALID_TEMP_C = 100.0
MIN_VALID_PRESSURE_KPA = 0.611  # point triple de l'eau ≈ 0.611657 kPa
MAX_VALID_PRESSURE_KPA = 105.0  # couvre 101.325 kPa avec marge


def _ensure_finite_real(value, label: str) -> float:
    """Vérifie qu'une valeur est un nombre réel fini (rejette bool, NaN, inf)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{label} doit être un nombre réel : {value!r}")

    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError(f"{label} doit être fini : {numeric!r}")

    return numeric


def calculate_water_saturation_pressure(temperature_C: float) -> float:
    """
    Pression de vapeur saturante de l'eau pure (kPa) selon Antoine (NIST).
    Domaine de validité : 0 à 100 °C.
    """
    temp = _ensure_finite_real(temperature_C, "La température")
    if temp < MIN_VALID_TEMP_C or temp > MAX_VALID_TEMP_C:
        raise ValueError(
            f"Température hors domaine de la corrélation d'Antoine ({MIN_VALID_TEMP_C}–{MAX_VALID_TEMP_C} °C) : {temp}."
        )

    p_mmhg = 10.0 ** (_ANTOINE_A - _ANTOINE_B / (_ANTOINE_C + temp))
    return p_mmhg * _MMHG_TO_KPA


def calculate_water_saturation_temperature(pressure_kpa: float) -> float:
    """
    Température d'ébullition (saturation) de l'eau pure (°C) à une pression
    absolue donnée (kPa), par inversion de l'équation d'Antoine (NIST).

    Domaine de validité : 0.611 à 105 kPa.
    """
    pressure = _ensure_finite_real(pressure_kpa, "La pression")
    if pressure < MIN_VALID_PRESSURE_KPA or pressure > MAX_VALID_PRESSURE_KPA:
        raise ValueError(
            f"Pression hors domaine de la corrélation d'Antoine "
            f"({MIN_VALID_PRESSURE_KPA}–{MAX_VALID_PRESSURE_KPA} kPa) : {pressure}."
        )

    p_mmhg = pressure / _MMHG_TO_KPA
    return _ANTOINE_B / (_ANTOINE_A - math.log10(p_mmhg)) - _ANTOINE_C


def calculate_latent_heat_water(temperature_C: float) -> float:
    """
    Chaleur latente de vaporisation de l'eau pure (kJ/kg) entre 0 et 100 °C.
    Ajustement quadratique sur les tables vapeur IAPWS-IF97 (erreur max < 0.5 kJ/kg).
    """
    temp = _ensure_finite_real(temperature_C, "La température")
    if temp < MIN_VALID_TEMP_C or temp > MAX_VALID_TEMP_C:
        raise ValueError(
            f"Température hors domaine pour h_fg ({MIN_VALID_TEMP_C}–{MAX_VALID_TEMP_C} °C) : {temp}."
        )

    return _HFG_C2 * temp * temp + _HFG_C1 * temp + _HFG_C0


def calculate_component_cp(component: str, temperature_C: float) -> float:
    """
    Capacité thermique massique d'un composant en phase liquide/aqueuse (kJ/(kg·K))
    selon les corrélations de Choi & Okos (1986), valables entre 0 et 100 °C.
    """
    temp = _ensure_finite_real(temperature_C, "La température")
    if temp < MIN_VALID_TEMP_C or temp > MAX_VALID_TEMP_C:
        raise ValueError(
            f"Température hors domaine pour Cp ({MIN_VALID_TEMP_C}–{MAX_VALID_TEMP_C} °C) : {temp}."
        )

    if component == "eau":
        return 4.1762 - 9.0864e-5 * temp + 5.4731e-6 * temp * temp
    if component == "lactose":  # glucide (carbohydrate)
        return 1.5488 + 1.9625e-3 * temp - 5.9399e-6 * temp * temp
    if component == "proteines":
        return 2.0082 + 1.2089e-3 * temp - 1.3129e-6 * temp * temp
    if component == "mineraux":  # cendres (ash)
        return 1.0926 + 1.8896e-3 * temp - 3.6817e-6 * temp * temp

    raise ValueError(f"Composant inconnu : {component}")


def calculate_mixture_cp(
    composition: Dict[str, float],
    temperature_C: Optional[float] = None,
) -> float:
    """
    Calcule la capacité thermique massique du mélange (kJ/(kg·K))
    par loi d'additivité massique.

    Paramètres
    ----------
    composition : dict
        Fractions massiques (ou débits massiques positifs) par composant.
    temperature_C : float, optionnel
        Si fourni, utilise les corrélations de Choi & Okos (1986) à cette
        température (recommandé pour les courants liquides).
        Si None, utilise les valeurs constantes de référence.
    """
    if not isinstance(composition, dict) or not composition:
        raise ValueError("La composition est invalide ou vide.")

    constant_cp_values = {
        "eau": CP_WATER,
        "lactose": CP_LACTOSE,
        "proteines": CP_PROTEIN,
        "mineraux": CP_MINERALS,
    }

    total_fraction = 0.0
    weighted_cp = 0.0

    for component, raw_fraction in composition.items():
        if component not in constant_cp_values:
            raise ValueError(f"Composant inconnu : {component}")

        fraction = _ensure_finite_real(raw_fraction, f"Fraction de {component}")
        if fraction < 0.0:
            raise ValueError(
                f"Une fraction massique ne peut pas être négative ({component} : {fraction})."
            )

        cp_comp = (
            calculate_component_cp(component, temperature_C)
            if temperature_C is not None
            else constant_cp_values[component]
        )
        weighted_cp += fraction * cp_comp
        total_fraction += fraction

    if total_fraction <= 0.0:
        raise ValueError("La somme des fractions massiques doit être strictement positive.")

    return weighted_cp / total_fraction


def calculate_boiling_point_elevation(
    lactose_mass: float,
    water_mass: float,
    mineral_mass: float = 0.0,
    mineral_molar_mass_g_mol: float = 65.0,
    mineral_vant_hoff: float = 1.8,
) -> Dict:
    """
    Estime l'élévation du point d'ébullition (EPE/BPE, °C) par loi
    ébullioscopique idéale.

    - La contribution du lactose (non-électrolyte, i = 1, M = 342.30 g/mol)
      est calculée exactement en approximation idéale.
    - La contribution des sels minéraux est estimée à titre indicatif
      (dépend fortement du profil ionique réel Ca/K/Na/Cl/phosphate/citrate).
    """
    lactose = _ensure_finite_real(lactose_mass, "La masse de lactose")
    water = _ensure_finite_real(water_mass, "La masse d'eau")
    minerals = _ensure_finite_real(mineral_mass, "La masse de minéraux")
    m_min_g = _ensure_finite_real(
        mineral_molar_mass_g_mol, "La masse molaire moyenne des minéraux"
    )
    i_min = _ensure_finite_real(
        mineral_vant_hoff, "Le facteur de van 't Hoff des minéraux"
    )

    if lactose < 0.0 or minerals < 0.0:
        raise ValueError("Les masses de solutés ne peuvent pas être négatives.")
    if water <= 0.0:
        raise ValueError("La masse d'eau doit être strictement positive.")
    if m_min_g <= 0.0 or i_min < 0.0:
        raise ValueError("Paramètres minéraux invalides.")

    lactose_molality = (lactose / MOLAR_MASS_LACTOSE_ANHYDROUS_KG) / water
    bpe_lactose = WATER_EBULLIOSCOPIC_CONSTANT * lactose_molality

    mineral_molality_eff = (minerals / (m_min_g / 1000.0)) * i_min / water
    bpe_minerals = WATER_EBULLIOSCOPIC_CONSTANT * mineral_molality_eff

    return {
        "lactose_molality_mol_kg": lactose_molality,
        "bpe_lactose_C": bpe_lactose,
        "bpe_minerals_estimate_C": bpe_minerals,
        "bpe_total_ideal_C": bpe_lactose + bpe_minerals,
    }


def calculate_sensible_heat(
    mass_flow: float,
    cp: float,
    initial_temp: float,
    final_temp: float,
) -> float:
    """
    Puissance de chaleur sensible (kW).
    - Positive : chaleur fournie (chauffage).
    - Négative : chaleur retirée (refroidissement).

    Unités : mass_flow (kg/h), cp (kJ/(kg·K)), températures (°C).
    """
    flow = _ensure_finite_real(mass_flow, "Le débit massique")
    heat_cap = _ensure_finite_real(cp, "La capacité thermique Cp")
    t_init = _ensure_finite_real(initial_temp, "La température initiale")
    t_final = _ensure_finite_real(final_temp, "La température finale")

    if flow < 0.0 or heat_cap < 0.0:
        raise ValueError("Le débit et Cp doivent être positifs ou nuls.")

    heat_kj_h = flow * heat_cap * (t_final - t_init)
    return heat_kj_h / 3600.0


def calculate_evaporation_energy(
    evaporated_water_flow: float,
    pressure_kpa: float = 30.0,
    temperature_C: Optional[float] = None,
) -> float:
    """
    Puissance latente de vaporisation de l'eau (kW).

    Si `temperature_C` est fournie, h_fg est évaluée à cette température.
    Sinon, h_fg est évaluée à la température de saturation de l'eau pure
    correspondant à `pressure_kpa`.
    """
    flow = _ensure_finite_real(evaporated_water_flow, "Le débit d'eau évaporée")
    if flow < 0.0:
        raise ValueError("Le débit évaporé doit être positif ou nul.")

    if temperature_C is not None:
        h_fg = calculate_latent_heat_water(temperature_C)
    else:
        t_sat = calculate_water_saturation_temperature(pressure_kpa)
        h_fg = calculate_latent_heat_water(t_sat)

    return (flow * h_fg) / 3600.0


def calculate_total_evaporation_energy(
    evaporated_water_flow: float,
    feed_flow: float,
    cp: float,
    initial_temp: float,
    evaporation_temp: float,
    pressure_kpa: float = 30.0,
) -> Dict:
    """
    Puissance thermique totale d'évaporation (kW) :
        P_tot = P_prechauffage + P_vaporisation

    h_fg est évaluée à la température de saturation de l'eau à `pressure_kpa`
    (prise en compte réelle de la pression sous vide).
    """
    t_sat = calculate_water_saturation_temperature(pressure_kpa)
    h_fg = calculate_latent_heat_water(t_sat)

    preheating_power = calculate_sensible_heat(
        feed_flow,
        cp,
        initial_temp,
        evaporation_temp,
    )
    evaporation_power = (
        _ensure_finite_real(evaporated_water_flow, "Le débit d'eau évaporée") * h_fg
    ) / 3600.0
    if evaporated_water_flow < 0.0:
        raise ValueError("Le débit évaporé doit être positif ou nul.")

    return {
        "preheating_kW": preheating_power,
        "evaporation_kW": evaporation_power,
        "total_kW": preheating_power + evaporation_power,
        "latent_heat_kJ_kg": h_fg,
        "water_saturation_temp_C": t_sat,
    }


def calculate_crystallization_heat(monohydrate_mass_flow: float) -> float:
    """
    Puissance thermique libérée lors de la cristallisation de l'α-lactose
    monohydraté (kW). Valeur négative car la cristallisation est exothermique.
    """
    flow = _ensure_finite_real(
        monohydrate_mass_flow, "Le débit de cristaux monohydratés"
    )
    if flow < 0.0:
        raise ValueError("Le débit de cristaux ne peut pas être négatif.")

    return (flow * HEAT_OF_CRYSTALLIZATION_ALPHA_MONO) / 3600.0

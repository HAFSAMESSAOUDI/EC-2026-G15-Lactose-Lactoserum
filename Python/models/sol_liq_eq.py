"""
Équilibre solide-liquide du lactose dans l'eau.

Corrélations documentées utilisées :
1. Solubilité finale totale à l'équilibre de mutarotation (McLeod, 2007,
   Thèse PhD Massey University, ajustée sur les données de référence
   Hudson / Hunziker & Nissen / Whittier) :
       S_tot(T) = 10.9109 * exp(0.02804 * T) / 100   [kg lactose anhydre / kg eau libre]
   Domaine de validité : 0 °C <= T <= 93.5 °C (domaine de stabilité de
   l'α-lactose monohydraté).

2. Constante d'équilibre de mutarotation [β]/[α] (Roetman & Buma, 1974 ;
   Visser, 1982) :
       Km(T) = [β] / [α] = 1.64 - 0.0027 * T   (T en °C, 0 <= T <= 93.5 °C)

3. Formes cristallines :
   - T < 93.5 °C : α-lactose monohydraté (C12H22O11·H2O, M = 360.315 g/mol),
     incorporant 1 mol H2O par mol de lactose anhydre (M = 342.30 g/mol),
     soit α_w = 18.015 / 342.30 ≈ 0.052629 kg H2O / kg lactose anhydre.
   - T >= 93.5 °C : β-lactose anhydre (domaine non couvert par la corrélation
     de solubilité de l'α-lactose monohydraté).

Hypothèses principales :
- Équilibre thermodynamique de mutarotation atteint (pas de cinétique limitante
  dans le bilan d'équilibre).
- Solubilité évaluée dans l'eau pure : l'influence des sels minéraux et des
  protéines résiduelles du lactosérum est négligée (identifiée comme limite).
"""

import math
from typing import Dict, Sequence


# Masses molaires (g/mol)
MOLAR_MASS_LACTOSE_ANHYDROUS = 342.30
MOLAR_MASS_WATER = 18.015
MOLAR_MASS_LACTOSE_MONOHYDRATE = MOLAR_MASS_LACTOSE_ANHYDROUS + MOLAR_MASS_WATER

# Stœchiométrie de l'α-lactose monohydraté
WATER_OF_CRYSTALLIZATION_RATIO = MOLAR_MASS_WATER / MOLAR_MASS_LACTOSE_ANHYDROUS
MONOHYDRATE_TO_ANHYDROUS_RATIO = (
    MOLAR_MASS_LACTOSE_MONOHYDRATE / MOLAR_MASS_LACTOSE_ANHYDROUS
)

# Domaine de validité thermodynamique de l'α-lactose monohydraté (°C)
MIN_VALID_TEMP_C = 0.0
ALPHA_BETA_TRANSITION_TEMP_C = 93.5

# Paramètres de la corrélation de solubilité totale (McLeod, 2007)
# C_eq (g lactose anhydre / 100 g eau) = MCLEOD_A * exp(MCLEOD_B * T_C)
MCLEOD_A = 10.9109
MCLEOD_B = 0.02804

# Paramètres d'équilibre de mutarotation Km = [β]/[α] (Roetman & Buma, 1974)
MUTAROTATION_A = 1.64
MUTAROTATION_B = 0.0027

# Valeur mentionnée dans le document de référence du projet (comparaison uniquement,
# NON utilisée dans les calculs du modèle)
DOCUMENT_REFERENCE_SOLUBILITY = 0.19
DOCUMENT_REFERENCE_TEMPERATURE = 12.0

# Données expérimentales classiques de référence (Whittier, 1944 / Hudson, 1908)
# Clé : température (°C), valeur : kg lactose anhydre / kg eau libre
EXPERIMENTAL_SOLUBILITY_DATA = {
    0.0: 0.119,
    15.0: 0.169,
    25.0: 0.216,
    30.0: 0.248,
    40.0: 0.326,
    50.0: 0.437,
    60.0: 0.584,
}


def _ensure_finite_real(value, label: str) -> float:
    """Vérifie qu'une valeur est un nombre réel fini (rejette bool, NaN, inf)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{label} doit être un nombre réel : {value!r}")

    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError(f"{label} doit être fini : {numeric!r}")

    return numeric


def _validate_temperature(temperature: float, allow_beta_regime: bool = False) -> float:
    """Valide la température dans le domaine du modèle."""
    temp = _ensure_finite_real(temperature, "La température")
    upper = 100.0 if allow_beta_regime else ALPHA_BETA_TRANSITION_TEMP_C

    if temp < MIN_VALID_TEMP_C or temp > upper:
        raise ValueError(
            f"Température hors domaine du modèle ({MIN_VALID_TEMP_C} à {upper} °C) : {temp} °C."
        )
    return temp


def get_stable_solid_form(temperature: float) -> str:
    """
    Identifie la forme cristalline thermodynamiquement stable à l'équilibre.

    - T < 93.5 °C : 'alpha_monohydrate'
    - 93.5 °C <= T <= 100 °C : 'beta_anhydrous'
    """
    temp = _validate_temperature(temperature, allow_beta_regime=True)
    if temp < ALPHA_BETA_TRANSITION_TEMP_C:
        return "alpha_monohydrate"
    return "beta_anhydrous"


def calculate_mutarotation_ratio(temperature: float) -> float:
    """
    Calcule le rapport d'équilibre de mutarotation Km(T) = [β] / [α].

    Corrélation empirique de Roetman & Buma (1974), T en °C, 0 <= T <= 93.5 °C.
    """
    temp = _validate_temperature(temperature)
    return MUTAROTATION_A - MUTAROTATION_B * temp


def calculate_solubility(temperature: float, form: str = "total") -> float:
    """
    Calcule la solubilité à l'équilibre du lactose dans l'eau pure.

    Corrélation de McLeod (2007), valable pour 0 <= T <= 93.5 °C
    (phase solide en équilibre : α-lactose monohydraté).

    Paramètres
    ----------
    temperature : float
        Température en °C (0 à 93.5 °C).
    form : str
        Forme souhaitée :
        - 'total'       : lactose total dissous (kg anhydre / kg eau libre)
        - 'alpha'       : part d'anomère α à l'équilibre (kg anhydre / kg eau libre)
        - 'beta'        : part d'anomère β à l'équilibre (kg anhydre / kg eau libre)
        - 'monohydrate' : solubilité exprimée en kg α-lactose monohydraté / kg eau libre

    Retourne
    --------
    float
        Solubilité en kg/kg d'eau libre.
    """
    temp = _validate_temperature(temperature)

    total_solubility = (MCLEOD_A * math.exp(MCLEOD_B * temp)) / 100.0

    if form == "total":
        return total_solubility
    if form == "monohydrate":
        return total_solubility * MONOHYDRATE_TO_ANHYDROUS_RATIO

    km = calculate_mutarotation_ratio(temp)
    if form == "alpha":
        return total_solubility / (1.0 + km)
    if form == "beta":
        return total_solubility * km / (1.0 + km)

    raise ValueError(
        f"Forme de solubilité inconnue : {form!r}. "
        "Valeurs acceptées : 'total', 'alpha', 'beta', 'monohydrate'."
    )


def calculate_saturation_ratio(
    lactose_mass: float,
    water_mass: float,
    temperature: float,
) -> float:
    """
    Rapport de saturation initial (avant cristallisation) :
        S_r = C_0 / C_sat(T)
    avec C_0 = lactose_mass / water_mass (kg lactose anhydre / kg eau libre).

    - S_r < 1  : solution sous-saturée
    - S_r == 1 : solution saturée
    - S_r > 1  : solution sursaturée
    """
    lactose = _ensure_finite_real(lactose_mass, "La masse de lactose")
    water = _ensure_finite_real(water_mass, "La masse d'eau")

    if lactose < 0.0:
        raise ValueError("La masse de lactose ne peut pas être négative.")
    if water <= 0.0:
        raise ValueError("La masse d'eau doit être strictement positive.")

    actual_concentration = lactose / water
    solubility = calculate_solubility(temperature, form="total")

    return actual_concentration / solubility


def calculate_supersaturation(
    lactose_mass: float,
    water_mass: float,
    temperature: float,
) -> float:
    """
    Sursaturation relative initiale :
        σ = (C_0 - C_sat) / C_sat = S_r - 1
    (adimensionnelle ; positive si la solution est sursaturée).
    """
    return calculate_saturation_ratio(lactose_mass, water_mass, temperature) - 1.0


def calculate_absolute_supersaturation(
    lactose_mass: float,
    water_mass: float,
    temperature: float,
) -> float:
    """
    Sursaturation absolue initiale :
        ΔC = C_0 - C_sat  (kg lactose anhydre / kg eau libre).
    """
    lactose = _ensure_finite_real(lactose_mass, "La masse de lactose")
    water = _ensure_finite_real(water_mass, "La masse d'eau")

    if lactose < 0.0:
        raise ValueError("La masse de lactose ne peut pas être négative.")
    if water <= 0.0:
        raise ValueError("La masse d'eau doit être strictement positive.")

    solubility = calculate_solubility(temperature, form="total")
    return (lactose / water) - solubility


def classify_solution_state(saturation_ratio: float, tol: float = 1e-9) -> str:
    """Classe l'état de la solution selon son rapport de saturation S_r."""
    if math.isinf(saturation_ratio) and saturation_ratio > 0:
        return "sursaturée"

    sr = _ensure_finite_real(saturation_ratio, "Le rapport de saturation")
    if sr < 0.0:
        raise ValueError("Le rapport de saturation ne peut pas être négatif.")

    if math.isclose(sr, 1.0, rel_tol=tol, abs_tol=tol):
        return "saturée"
    if sr > 1.0:
        return "sursaturée"
    return "sous-saturée"


def calculate_dissolved_lactose(water_mass: float, temperature: float) -> float:
    """
    Masse maximale de lactose anhydre dissoute à l'équilibre
    dans une masse donnée d'eau libre (kg).
    """
    water = _ensure_finite_real(water_mass, "La masse d'eau")
    if water < 0.0:
        raise ValueError("La masse d'eau doit être positive ou nulle.")

    return water * calculate_solubility(temperature, form="total")


def calculate_crystallized_lactose(
    lactose_mass: float,
    water_mass: float,
    temperature: float,
    account_for_hydration: bool = True,
) -> Dict:
    """
    Calcule l'équilibre thermodynamique de cristallisation du lactose.

    En dessous de 93.5 °C, le lactose cristallise sous forme
    d'α-lactose monohydraté (C12H22O11·H2O). Lorsque
    `account_for_hydration=True`, l'eau incorporée dans le réseau cristallin
    est soustraite de l'eau libre disponible pour dissoudre le lactose :

        m_lac_diss = S(T) * (m_eau_0 - α_w * m_cryst_anhyd)
        m_cryst_anhyd = (m_lac_0 - S(T) * m_eau_0) / (1 - α_w * S(T))

    où α_w = M_H2O / M_lactose_anhydre ≈ 0.052629 kg/kg.

    Retourne un dictionnaire détaillé distinguant lactose anhydre cristallisé,
    cristaux monohydratés, eau de cristallisation, eau libre restante et
    lactose restant dissous.
    """
    lactose = _ensure_finite_real(lactose_mass, "La masse de lactose")
    water = _ensure_finite_real(water_mass, "La masse d'eau")
    temp = _validate_temperature(temperature)

    if lactose < 0.0 or water < 0.0:
        raise ValueError("Les masses doivent être positives ou nulles.")

    solubility = calculate_solubility(temp, form="total")
    alpha_solubility = calculate_solubility(temp, form="alpha")
    beta_solubility = calculate_solubility(temp, form="beta")
    km = calculate_mutarotation_ratio(temp)
    solid_phase = get_stable_solid_form(temp)

    # Cas limite sans eau libre
    if water == 0.0:
        if lactose == 0.0:
            return {
                "dissolved_lactose_kg": 0.0,
                "crystallized_lactose_kg": 0.0,
                "crystallized_monohydrate_kg": 0.0,
                "water_of_crystallization_kg": 0.0,
                "free_water_kg": 0.0,
                "solubility_kg_per_kg_water": solubility,
                "alpha_solubility_kg_per_kg_water": alpha_solubility,
                "beta_solubility_kg_per_kg_water": beta_solubility,
                "mutarotation_ratio_beta_alpha": km,
                "saturation_ratio": 0.0,
                "supersaturation": -1.0,
                "absolute_supersaturation_kg_per_kg_water": -solubility,
                "solution_state": "sous-saturée",
                "solid_phase": solid_phase,
            }
        # Sans eau, aucune hydratation possible : solide anhydre résiduel
        return {
            "dissolved_lactose_kg": 0.0,
            "crystallized_lactose_kg": lactose,
            "crystallized_monohydrate_kg": lactose,
            "water_of_crystallization_kg": 0.0,
            "free_water_kg": 0.0,
            "solubility_kg_per_kg_water": solubility,
            "alpha_solubility_kg_per_kg_water": alpha_solubility,
            "beta_solubility_kg_per_kg_water": beta_solubility,
            "mutarotation_ratio_beta_alpha": km,
            "saturation_ratio": math.inf,
            "supersaturation": math.inf,
            "absolute_supersaturation_kg_per_kg_water": math.inf,
            "solution_state": "sursaturée",
            "solid_phase": solid_phase,
        }

    initial_concentration = lactose / water
    saturation_ratio = initial_concentration / solubility
    supersaturation = saturation_ratio - 1.0
    absolute_supersaturation = initial_concentration - solubility
    solution_state = classify_solution_state(saturation_ratio)

    max_dissolved_initial = water * solubility

    if lactose <= max_dissolved_initial:
        crystallized_anhydrous = 0.0
        water_of_cryst = 0.0
        free_water = water
        dissolved_lactose = lactose
        crystallized_monohydrate = 0.0
    elif account_for_hydration:
        denominator = 1.0 - WATER_OF_CRYSTALLIZATION_RATIO * solubility
        if denominator <= 0.0:
            # Cas extrême mathématique (non atteint pour T <= 93.5 °C où S <= 1.50)
            crystallized_anhydrous = min(
                lactose, water / WATER_OF_CRYSTALLIZATION_RATIO
            )
        else:
            crystallized_anhydrous = (lactose - max_dissolved_initial) / denominator
            max_by_water = water / WATER_OF_CRYSTALLIZATION_RATIO
            crystallized_anhydrous = min(crystallized_anhydrous, lactose, max_by_water)
            crystallized_anhydrous = max(crystallized_anhydrous, 0.0)

        water_of_cryst = crystallized_anhydrous * WATER_OF_CRYSTALLIZATION_RATIO
        free_water = max(water - water_of_cryst, 0.0)
        dissolved_lactose = max(lactose - crystallized_anhydrous, 0.0)
        crystallized_monohydrate = crystallized_anhydrous + water_of_cryst
    else:
        crystallized_anhydrous = lactose - max_dissolved_initial
        water_of_cryst = 0.0
        free_water = water
        dissolved_lactose = max_dissolved_initial
        crystallized_monohydrate = crystallized_anhydrous

    return {
        "dissolved_lactose_kg": dissolved_lactose,
        "crystallized_lactose_kg": crystallized_anhydrous,
        "crystallized_monohydrate_kg": crystallized_monohydrate,
        "water_of_crystallization_kg": water_of_cryst,
        "free_water_kg": free_water,
        "solubility_kg_per_kg_water": solubility,
        "alpha_solubility_kg_per_kg_water": alpha_solubility,
        "beta_solubility_kg_per_kg_water": beta_solubility,
        "mutarotation_ratio_beta_alpha": km,
        "saturation_ratio": saturation_ratio,
        "supersaturation": supersaturation,
        "absolute_supersaturation_kg_per_kg_water": absolute_supersaturation,
        "solution_state": solution_state,
        "solid_phase": solid_phase,
    }


def calculate_crystallization_yield(
    initial_lactose_mass: float,
    crystallized_lactose_mass: float,
) -> float:
    """
    Rendement de cristallisation (%) exprimé en base lactose anhydre :
        Y = (m_cryst_anhydre / m_lactose_initial) * 100
    """
    initial = _ensure_finite_real(initial_lactose_mass, "La masse initiale")
    crystallized = _ensure_finite_real(crystallized_lactose_mass, "La masse cristallisée")

    if initial <= 0.0:
        raise ValueError("La masse initiale de lactose doit être strictement positive.")
    if crystallized < 0.0:
        raise ValueError("La masse cristallisée ne peut pas être négative.")
    if crystallized > initial * (1.0 + 1e-9):
        raise ValueError(
            f"Rendement impossible (> 100 %) : {crystallized} > {initial}."
        )

    yield_pct = (crystallized / initial) * 100.0
    return min(yield_pct, 100.0)


def calculate_multistage_crystallization(
    lactose_mass: float,
    water_mass: float,
    temperatures: Sequence[float],
    account_for_hydration: bool = True,
) -> Dict:
    """
    Simule la trajectoire d'équilibre d'un refroidissement par paliers
    successifs (par exemple [45.0, 30.0, 15.0] °C).

    À chaque palier, seule la phase liquide restante participe au nouvel
    équilibre ; les cristaux déjà formés restent en phase solide.
    """
    remaining_lactose = _ensure_finite_real(lactose_mass, "La masse de lactose")
    remaining_water = _ensure_finite_real(water_mass, "La masse d'eau")

    if remaining_lactose < 0.0 or remaining_water < 0.0:
        raise ValueError("Les masses doivent être positives ou nulles.")
    if not temperatures:
        raise ValueError("Il faut au moins une température de cristallisation.")

    validated_temps = [_validate_temperature(t) for t in temperatures]
    if any(
        validated_temps[i] <= validated_temps[i + 1]
        for i in range(len(validated_temps) - 1)
    ):
        raise ValueError(
            "Les températures de cristallisation doivent être strictement décroissantes."
        )

    stages = []
    cumulative_anhydrous = 0.0
    cumulative_monohydrate = 0.0
    cumulative_water_cryst = 0.0

    for idx, temp in enumerate(validated_temps, start=1):
        step = calculate_crystallized_lactose(
            lactose_mass=remaining_lactose,
            water_mass=remaining_water,
            temperature=temp,
            account_for_hydration=account_for_hydration,
        )

        incremental_anhydrous = step["crystallized_lactose_kg"]
        incremental_monohydrate = step["crystallized_monohydrate_kg"]
        incremental_water_cryst = step["water_of_crystallization_kg"]

        cumulative_anhydrous += incremental_anhydrous
        cumulative_monohydrate += incremental_monohydrate
        cumulative_water_cryst += incremental_water_cryst

        remaining_lactose = step["dissolved_lactose_kg"]
        remaining_water = step["free_water_kg"]

        cum_yield = (
            calculate_crystallization_yield(lactose_mass, cumulative_anhydrous)
            if lactose_mass > 0.0
            else 0.0
        )

        stages.append(
            {
                "stage": idx,
                "temperature_C": temp,
                "solubility_kg_per_kg_water": step["solubility_kg_per_kg_water"],
                "saturation_ratio_inlet": step["saturation_ratio"],
                "supersaturation_inlet": step["supersaturation"],
                "solution_state_inlet": step["solution_state"],
                "incremental_crystallized_kg": incremental_anhydrous,
                "incremental_monohydrate_kg": incremental_monohydrate,
                "incremental_water_of_cryst_kg": incremental_water_cryst,
                "cumulative_crystallized_kg": cumulative_anhydrous,
                "cumulative_monohydrate_kg": cumulative_monohydrate,
                "cumulative_water_of_cryst_kg": cumulative_water_cryst,
                "dissolved_lactose_kg": remaining_lactose,
                "free_water_kg": remaining_water,
                "cumulative_yield_percent": cum_yield,
                "solid_phase": step["solid_phase"],
            }
        )

    final_state = {
        "dissolved_lactose_kg": remaining_lactose,
        "crystallized_lactose_kg": cumulative_anhydrous,
        "crystallized_monohydrate_kg": cumulative_monohydrate,
        "water_of_crystallization_kg": cumulative_water_cryst,
        "free_water_kg": remaining_water,
        "solubility_kg_per_kg_water": stages[-1]["solubility_kg_per_kg_water"],
        "saturation_ratio": stages[0]["saturation_ratio_inlet"],
        "supersaturation": stages[0]["supersaturation_inlet"],
        "solid_phase": stages[-1]["solid_phase"],
    }

    return {
        "stages": stages,
        "final": final_state,
    }


def calculate_cake_separation(
    cryst_result: Dict,
    protein_mass: float,
    mineral_mass: float,
    mother_liquor_retention: float,
) -> Dict:
    """
    Modélise la séparation solide-liquide (centrifugation / filtration)
    avec rétention d'une fraction de la liqueur mère dans le gâteau humide.

    Paramètres
    ----------
    cryst_result : dict
        Résultat final de cristallisation (`crystallized_lactose_kg`,
        `water_of_crystallization_kg`, `free_water_kg`, `dissolved_lactose_kg`).
    protein_mass : float
        Masse de protéines présentes dans le concentrat (phase liquide, kg/h).
    mineral_mass : float
        Masse de minéraux présents dans le concentrat (phase liquide, kg/h).
    mother_liquor_retention : float
        Fraction massique de la liqueur mère totale retenue dans le gâteau
        humide (0 = lavage parfait, 1 = aucune séparation).
    """
    proteins = _ensure_finite_real(protein_mass, "La masse de protéines")
    minerals = _ensure_finite_real(mineral_mass, "La masse de minéraux")
    retention = _ensure_finite_real(
        mother_liquor_retention, "La fraction de liqueur mère retenue"
    )

    if proteins < 0.0 or minerals < 0.0:
        raise ValueError("Les masses d'impuretés ne peuvent pas être négatives.")
    if not 0.0 <= retention <= 1.0:
        raise ValueError(
            "La fraction de liqueur mère retenue doit être comprise entre 0 et 1."
        )

    cryst_anhydrous = _ensure_finite_real(
        cryst_result["crystallized_lactose_kg"], "crystallized_lactose_kg"
    )
    water_of_cryst = _ensure_finite_real(
        cryst_result["water_of_crystallization_kg"], "water_of_crystallization_kg"
    )
    free_water = _ensure_finite_real(cryst_result["free_water_kg"], "free_water_kg")
    dissolved_lactose = _ensure_finite_real(
        cryst_result["dissolved_lactose_kg"], "dissolved_lactose_kg"
    )

    # Phase liquide entraînée dans le gâteau humide
    entrained_free_water = retention * free_water
    entrained_lactose = retention * dissolved_lactose
    entrained_proteins = retention * proteins
    entrained_minerals = retention * minerals

    # Gâteau humide (cristaux + eau de cristallisation + liqueur mère entraînée)
    cake = {
        "eau": water_of_cryst + entrained_free_water,
        "lactose": cryst_anhydrous + entrained_lactose,
        "proteines": entrained_proteins,
        "mineraux": entrained_minerals,
    }

    # Liqueur mère évacuée
    mother_liquor = {
        "eau": (1.0 - retention) * free_water,
        "lactose": (1.0 - retention) * dissolved_lactose,
        "proteines": (1.0 - retention) * proteins,
        "mineraux": (1.0 - retention) * minerals,
    }

    # Produit séché (élimination uniquement de l'eau libre entraînée ;
    # l'eau de cristallisation du monohydrate reste liée au cristal)
    dry_product = {
        "eau": water_of_cryst,
        "lactose": cake["lactose"],
        "proteines": cake["proteines"],
        "mineraux": cake["mineraux"],
    }
    dryer_vapor = {
        "eau": entrained_free_water,
        "lactose": 0.0,
        "proteines": 0.0,
        "mineraux": 0.0,
    }

    cake_total = sum(cake.values())
    dry_total = sum(dry_product.values())
    monohydrate_mass = cryst_anhydrous + water_of_cryst
    initial_lactose = cryst_anhydrous + dissolved_lactose

    return {
        "cake": cake,
        "mother_liquor": mother_liquor,
        "dry_product": dry_product,
        "dryer_vapor": dryer_vapor,
        "metrics": {
            "entrained_free_water_kg": entrained_free_water,
            "entrained_dissolved_lactose_kg": entrained_lactose,
            "wet_cake_moisture_percent": (
                entrained_free_water / cake_total * 100.0 if cake_total > 0.0 else 0.0
            ),
            "cake_lactose_recovery_percent": (
                cake["lactose"] / initial_lactose * 100.0
                if initial_lactose > 0.0
                else 0.0
            ),
            "crystal_purity_dry_percent": (
                monohydrate_mass / dry_total * 100.0 if dry_total > 0.0 else 0.0
            ),
            "lactose_purity_dry_percent": (
                dry_product["lactose"] / dry_total * 100.0 if dry_total > 0.0 else 0.0
            ),
        },
    }

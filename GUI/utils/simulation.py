"""
Passerelle scientifique entre l'interface GUI/ et les modèles Python/.

Toutes les équations physiques, bilans matière, propriétés thermodynamiques
et vérifications proviennent exclusivement de `Python/models/` et
`Python/validation/`. Aucune équation n'est dupliquée ici.
"""

from copy import deepcopy
from pathlib import Path
import sys
from typing import Dict, List, Optional, Tuple

import numpy as np
from scipy.optimize import minimize
import streamlit as st

# Garantit que la racine du dépôt est sur sys.path quel que soit le point d'entrée
_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from Python.models.balances import COMPONENTS, Stream, check_mass_balance  # noqa: E402
from Python.models.scenarios import (  # noqa: E402
    DEFAULT_PARAMETERS,
    compare_scenarios,
    create_scenario,
    duplicate_scenario,
    update_scenario,
    validate_parameters,
)
from Python.models.sol_liq_eq import (  # noqa: E402
    ALPHA_BETA_TRANSITION_TEMP_C,
    DOCUMENT_REFERENCE_SOLUBILITY,
    DOCUMENT_REFERENCE_TEMPERATURE,
    EXPERIMENTAL_SOLUBILITY_DATA,
    MIN_VALID_TEMP_C,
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
from Python.models.solver import simulate_process  # noqa: E402
from Python.models.thermodynamics import (  # noqa: E402
    calculate_boiling_point_elevation,
    calculate_component_cp,
    calculate_crystallization_heat,
    calculate_evaporation_energy,
    calculate_latent_heat_water,
    calculate_mixture_cp,
    calculate_sensible_heat,
    calculate_total_evaporation_energy,
    calculate_water_saturation_pressure,
    calculate_water_saturation_temperature,
)
from Python.validation.balance_checks import verify_all_balances  # noqa: E402
from Python.validation.reference_comparison import (  # noqa: E402
    REFERENCE_SCALARS,
    REFERENCE_STREAMS,
    compare_with_reference,
)
from Python.validation.unit_checks import verify_units_and_limits  # noqa: E402


def get_default_parameters() -> Dict:
    """Retourne une copie profonde des paramètres de référence du modèle."""
    return deepcopy(DEFAULT_PARAMETERS)


@st.cache_data(show_spinner=False)
def run_cached_simulation(params_frozen: Tuple) -> Dict:
    """Exécute simulate_process avec mise en cache Streamlit."""
    params = _unfreeze_params(params_frozen)
    return simulate_process(params)


def _freeze_params(params: Dict) -> Tuple:
    """Convertit un dictionnaire de paramètres en structure hashable pour cache."""
    items = []
    for k in sorted(params.keys()):
        v = params[k]
        if isinstance(v, dict):
            items.append((k, tuple(sorted(v.items()))))
        elif isinstance(v, list):
            items.append((k, tuple(v)))
        else:
            items.append((k, v))
    return tuple(items)


def _unfreeze_params(frozen: Tuple) -> Dict:
    """Reconstruit le dictionnaire de paramètres depuis sa forme hashable."""
    out = {}
    for k, v in frozen:
        if k == "feed_composition":
            out[k] = dict(v)
        elif k == "crystallization_temperatures":
            out[k] = list(v)
        else:
            out[k] = v
    return out


def run_simulation(parameters: Optional[Dict] = None) -> Dict:
    """Point d'entrée unifié de simulation pour toutes les pages GUI."""
    merged = get_default_parameters()
    if parameters:
        merged.update(deepcopy(parameters))
    return run_cached_simulation(_freeze_params(merged))


def init_session_state() -> None:
    """Initialise les paramètres actifs et le laboratoire de scénarios."""
    if "active_params" not in st.session_state:
        st.session_state["active_params"] = get_default_parameters()

    if "scenarios" not in st.session_state:
        ref = create_scenario("Référence (nominal)", get_default_parameters())
        opt_params = get_default_parameters()
        opt_params.update(
            {
                "ro_dry_matter": 0.25,
                "evap_dry_matter": 0.65,
                "evap_pressure": 25.0,
                "evap_temperature": 67.0,
                "crystallization_temperatures": [45.0, 28.0, 10.0],
            }
        )
        opt = create_scenario("Haute récupération (pré-configuré)", opt_params)
        custom = create_scenario("Personnalisé", get_default_parameters())
        st.session_state["scenarios"] = [ref, opt, custom]


def get_active_params() -> Dict:
    """Retourne les paramètres actifs stockés en session."""
    init_session_state()
    return deepcopy(st.session_state["active_params"])


def set_active_params(params: Dict) -> None:
    """Valide et met à jour les paramètres actifs en session."""
    validate_parameters(params)
    st.session_state["active_params"] = deepcopy(params)


def reset_active_params() -> None:
    """Réinitialise les paramètres actifs aux valeurs par défaut."""
    st.session_state["active_params"] = get_default_parameters()


@st.cache_data(show_spinner=False)
def optimize_process_slsqp(
    base_params_frozen: Tuple,
    weight_yield: float = 0.6,
    weight_energy: float = 0.4,
    ro_dm_bounds: Tuple[float, float] = (0.10, 0.28),
    evap_dm_bounds: Tuple[float, float] = (0.45, 0.72),
    evap_pressure_bounds: Tuple[float, float] = (15.0, 50.0),
    final_temp_bounds: Tuple[float, float] = (8.0, 25.0),
) -> Dict:
    """
    Optimisation multi-objectif pondérée par scipy.optimize.minimize (SLSQP)
    sur le modèle réel `simulate_process`.

    Variables de décision :
    - x[0] : ro_dry_matter (fraction massique MS sortie OI)
    - x[1] : evap_dry_matter (fraction massique MS sortie évaporateur)
    - x[2] : evap_pressure (kPa)
    - x[3] : final_crystallization_temp (°C)

    À chaque itération, `evap_temperature` est ajustée à
    `T_sat(P_evap) + BPE_lactose + 0.5 °C` pour garantir une ébullition
    physiquement réalisable tout en évitant la dégradation thermique.
    """
    base_params = _unfreeze_params(base_params_frozen)
    base_sim = simulate_process(base_params)
    base_yield = max(base_sim["results"]["crystallization_yield_percent"], 1e-6)
    base_energy = max(base_sim["results"]["evaporation_energy_kW"], 1e-6)

    def _eval_candidate(x: np.ndarray) -> Tuple[float, Optional[Dict]]:
        ro_dm, evap_dm, p_evap, t_final = [float(v) for v in x]
        if evap_dm <= ro_dm + 0.02:
            return 1e6, None

        cand = deepcopy(base_params)
        t_sat = calculate_water_saturation_temperature(p_evap)
        # Estimation préliminaire pour fixer T_evap >= T_sat + BPE_lactose
        cand["ro_enabled"] = True
        cand["ro_mode"] = "target_dry_matter"
        cand["ro_dry_matter"] = ro_dm
        cand["evap_dry_matter"] = evap_dm
        cand["evap_pressure"] = p_evap
        cand["evap_temperature"] = min(t_sat + 2.5, 95.0)

        # Palier décroissant cohérent autour de t_final
        t_mid = max(t_final + 10.0, 25.0)
        t_high = max(t_mid + 12.0, 42.0)
        if t_high > 90.0:
            t_high = 90.0
        cand["crystallization_temperatures"] = [round(t_high, 2), round(t_mid, 2), round(t_final, 2)]

        try:
            sim = simulate_process(cand)
        except Exception:
            return 1e6, None

        # Ajustement exact T_evap = T_sat + BPE_lactose
        bpe_lac = sim["results"]["boiling_point_elevation_lactose_C"]
        cand["evap_temperature"] = round(min(t_sat + bpe_lac + 0.2, 95.0), 2)
        try:
            sim = simulate_process(cand)
        except Exception:
            return 1e6, None

        y_pct = sim["results"]["crystallization_yield_percent"]
        e_kw = sim["results"]["evaporation_energy_kW"]
        # Fonction objectif normalisée : minimiser (w_E * E/E0 - w_Y * Y/Y0)
        obj = weight_energy * (e_kw / base_energy) - weight_yield * (y_pct / base_yield)
        return obj, sim

    x0 = np.array(
        [
            float(np.clip(base_params["ro_dry_matter"], *ro_dm_bounds)),
            float(np.clip(base_params["evap_dry_matter"], *evap_dm_bounds)),
            float(np.clip(base_params["evap_pressure"], *evap_pressure_bounds)),
            float(np.clip(base_params["crystallization_temperatures"][-1], *final_temp_bounds)),
        ]
    )

    bounds = [ro_dm_bounds, evap_dm_bounds, evap_pressure_bounds, final_temp_bounds]
    constraints = ({"type": "ineq", "fun": lambda x: x[1] - x[0] - 0.05},)

    res = minimize(
        lambda x: _eval_candidate(x)[0],
        x0=x0,
        method="SLSQP",
        bounds=bounds,
        constraints=constraints,
        options={"maxiter": 60, "ftol": 1e-4},
    )

    _, opt_sim = _eval_candidate(res.x)
    if opt_sim is None:
        opt_sim = base_sim

    return {
        "success": bool(res.success),
        "message": str(res.message),
        "nit": int(getattr(res, "nit", 0)),
        "objective_value": float(res.fun),
        "baseline_simulation": base_sim,
        "optimized_simulation": opt_sim,
        "optimized_parameters": opt_sim["parameters"],
    }

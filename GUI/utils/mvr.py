"""
Module GUI d'évaluation thermodynamique de la Recompression Mécanique de Vapeur (MVR)
pour l'évaporateur sous vide du procédé lactose.

Toutes les propriétés de l'eau/vapeur (T_sat, P_sat, h_fg) proviennent exclusivement
de `Python/models/thermodynamics.py`. Aucun fichier hors `GUI/` n'est modifié.
"""

from typing import Dict
import streamlit as st

from GUI.utils.simulation import (
    calculate_latent_heat_water,
    calculate_water_saturation_pressure,
    calculate_water_saturation_temperature,
)

# Constantes thermodynamiques vapeur d'eau (gaz parfait polyatomique sur plage sous vide)
_GAMMA_STEAM = 1.32
_R_STEAM_KJ_KG_K = 0.46152  # R / M_H2O = 8.31446 / 18.01528


def init_mvr_state() -> None:
    """Initialise les paramètres MVR dans la session Streamlit."""
    if "mvr_enabled" not in st.session_state:
        st.session_state["mvr_enabled"] = True
    if "mvr_delta_t_pinch" not in st.session_state:
        st.session_state["mvr_delta_t_pinch"] = 6.0  # °C écart échangeur calandre
    if "mvr_efficiency" not in st.session_state:
        st.session_state["mvr_efficiency"] = 0.75  # rendement isentropique compresseur


def get_mvr_state() -> Dict:
    """Retourne les réglages MVR actifs de la session."""
    init_mvr_state()
    return {
        "mvr_enabled": bool(st.session_state["mvr_enabled"]),
        "mvr_delta_t_pinch": float(st.session_state["mvr_delta_t_pinch"]),
        "mvr_efficiency": float(st.session_state["mvr_efficiency"]),
    }


def set_mvr_state(enabled: bool, delta_t_pinch: float, efficiency: float) -> None:
    """Met à jour les réglages MVR dans la session."""
    st.session_state["mvr_enabled"] = bool(enabled)
    st.session_state["mvr_delta_t_pinch"] = float(delta_t_pinch)
    st.session_state["mvr_efficiency"] = float(efficiency)


def compute_mvr_performance(
    evaporated_water_kg_h: float,
    evap_pressure_kpa: float,
    evap_temp_C: float,
    bpe_lactose_C: float,
    preheating_kW: float,
    vaporization_kW: float,
    delta_t_pinch_C: float = 6.0,
    compressor_efficiency: float = 0.75,
    mvr_enabled: bool = True,
) -> Dict:
    """
    Calcule les performances thermodynamiques d'une boucle MVR couplée à l'évaporateur.

    Principe :
    - La vapeur issue du séparateur à (P_evap, T_sat) est comprimée mécaniquement
      jusqu'à P_comp = P_sat(T_cond) où T_cond = max(T_evap, T_sat + EPE) + ΔT_pinch.
    - La chaleur latente de condensation est recyclée vers la calandre de l'évaporateur,
      remplaçant la quasi-totalité de la vapeur vive de vaporisation.
    """
    t_sat_suction = calculate_water_saturation_temperature(evap_pressure_kpa)
    t_boiling_eff = max(evap_temp_C, t_sat_suction + bpe_lactose_C)
    t_cond_discharge = min(t_boiling_eff + delta_t_pinch_C, 125.0)
    delta_t_lift = max(t_cond_discharge - t_sat_suction, 0.5)

    p_discharge_kpa = calculate_water_saturation_pressure(t_cond_discharge)
    compression_ratio = max(p_discharge_kpa / max(evap_pressure_kpa, 1e-3), 1.01)

    m_dot_kg_s = max(evaporated_water_kg_h, 0.0) / 3600.0
    t_suction_k = t_sat_suction + 273.15

    # Travail isentropique spécifique (kJ/kg) puis réel avec rendement compresseur
    exp_k = (_GAMMA_STEAM - 1.0) / _GAMMA_STEAM
    w_isen_kj_kg = (
        (_GAMMA_STEAM / (_GAMMA_STEAM - 1.0))
        * _R_STEAM_KJ_KG_K
        * t_suction_k
        * (compression_ratio ** exp_k - 1.0)
    )
    eta = max(min(compressor_efficiency, 0.95), 0.35)
    w_real_kj_kg = w_isen_kj_kg / eta
    compressor_power_kW = m_dot_kg_s * w_real_kj_kg

    # Température de surchauffe en sortie compresseur
    t_discharge_superheat_C = (t_suction_k * (1.0 + (compression_ratio ** exp_k - 1.0) / eta)) - 273.15

    h_fg_cond = calculate_latent_heat_water(min(t_cond_discharge, 100.0))
    recovered_latent_kW = min(m_dot_kg_s * h_fg_cond, vaporization_kW) if mvr_enabled else 0.0

    # Énergie totale conventionnelle vs MVR
    conventional_total_kW = preheating_kW + vaporization_kW
    if mvr_enabled:
        makeup_thermal_kW = max(conventional_total_kW - recovered_latent_kW, preheating_kW * 0.35)
        mvr_total_energy_kW = compressor_power_kW + makeup_thermal_kW
        cop_mvr = recovered_latent_kW / max(compressor_power_kW, 1e-6)
        energy_savings_pct = (
            max(0.0, (conventional_total_kW - mvr_total_energy_kW) / conventional_total_kW * 100.0)
            if conventional_total_kW > 0
            else 0.0
        )
    else:
        makeup_thermal_kW = conventional_total_kW
        mvr_total_energy_kW = conventional_total_kW
        cop_mvr = 0.0
        energy_savings_pct = 0.0

    return {
        "mvr_enabled": mvr_enabled,
        "t_sat_suction_C": t_sat_suction,
        "t_cond_discharge_C": t_cond_discharge,
        "t_discharge_superheat_C": t_discharge_superheat_C,
        "delta_t_lift_C": delta_t_lift,
        "p_suction_kpa": evap_pressure_kpa,
        "p_discharge_kpa": p_discharge_kpa,
        "compression_ratio": compression_ratio,
        "compressor_power_kW": compressor_power_kW,
        "recovered_latent_kW": recovered_latent_kW,
        "makeup_thermal_kW": makeup_thermal_kW,
        "conventional_total_kW": conventional_total_kW,
        "mvr_total_energy_kW": mvr_total_energy_kW,
        "cop_mvr": cop_mvr,
        "energy_savings_pct": energy_savings_pct,
        "specific_elec_kwh_per_ton": (
            (compressor_power_kW / (evaporated_water_kg_h / 1000.0))
            if evaporated_water_kg_h > 0
            else 0.0
        ),
    }

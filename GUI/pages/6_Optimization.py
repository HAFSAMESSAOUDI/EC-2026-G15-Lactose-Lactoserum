"""
Page 6 – Optimization : Optimisation scientifique multi-objectif (SciPy SLSQP)
et analyse de sensibilité du procédé.
"""

from copy import deepcopy
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

_REPO_ROOT = Path(__file__).resolve().parents[2]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from GUI.components.charts import (
    GOLD,
    NAVY,
    RUST,
    TEAL,
    apply_scientific_layout,
    render_chart_with_download,
    style_secondary_yaxis,
)
from GUI.components.metrics import (
    render_export_toolbar,
    render_kpi_card,
    render_methodology_panel,
    render_page_header,
)
from GUI.components.sidebar import render_sidebar
from GUI.utils.formatting import fmt_num
from GUI.utils.simulation import (
    _freeze_params,
    calculate_water_saturation_temperature,
    create_scenario,
    get_active_params,
    optimize_process_slsqp,
    run_simulation,
    set_active_params,
)


st.set_page_config(
    page_title="Optimization | LactoSim Studio",
    page_icon="🎯",
    layout="wide",
)

sim_base = render_sidebar()
base_params = get_active_params()

render_page_header(
    eyebrow="Page 6 · Optimisation numérique (SciPy SLSQP)",
    title="Optimization — Compromis rendement / énergie",
    subtitle=(
        "Optimisation sous contraintes via `scipy.optimize.minimize` (SLSQP) sur le modèle complet "
        "`simulate_process` : maximisation du rendement de cristallisation et minimisation de la "
        "puissance thermique d'évaporation."
    ),
)

col_cfg, col_res = st.columns([1.0, 1.6])

with col_cfg:
    st.markdown("#### Formulation du problème")
    w_yield = st.slider(
        "Poids objectif : Maximiser le rendement",
        min_value=0.0,
        max_value=1.0,
        value=0.60,
        step=0.05,
    )
    w_energy = 1.0 - w_yield
    st.caption(f"Poids objectif : Minimiser l'énergie = **{w_energy:.2f}** (w_Y + w_E = 1,00)")

    st.markdown("**Bornes physiques des variables de décision :**")
    ro_range = st.slider("MS sortie OI (%)", 8.0, 32.0, (12.0, 28.0), 1.0)
    evap_range = st.slider("MS sortie évaporateur (%)", 40.0, 75.0, (48.0, 70.0), 1.0)
    press_range = st.slider("Pression évaporateur (kPa)", 10.0, 80.0, (15.0, 50.0), 1.0)
    tfin_range = st.slider("Température finale cristallisation (°C)", 5.0, 25.0, (8.0, 22.0), 1.0)

opt_result = optimize_process_slsqp(
    base_params_frozen=_freeze_params(base_params),
    weight_yield=float(w_yield),
    weight_energy=float(w_energy),
    ro_dm_bounds=(ro_range[0] / 100.0, ro_range[1] / 100.0),
    evap_dm_bounds=(evap_range[0] / 100.0, evap_range[1] / 100.0),
    evap_pressure_bounds=(float(press_range[0]), float(press_range[1])),
    final_temp_bounds=(float(tfin_range[0]), float(tfin_range[1])),
)

base_r = opt_result["baseline_simulation"]["results"]
opt_r = opt_result["optimized_simulation"]["results"]
opt_p = opt_result["optimized_parameters"]

with col_res:
    if opt_result["success"]:
        st.success(f"Convergence SLSQP atteinte ({opt_result['nit']} itérations) : {opt_result['message']}")
    else:
        st.info(f"Solution SLSQP calculée ({opt_result['nit']} itérations) : {opt_result['message']}")

    k1, k2, k3, k4 = st.columns(4)
    with k1:
        delta_y = opt_r["crystallization_yield_percent"] - base_r["crystallization_yield_percent"]
        render_kpi_card(
            "Rendement optimisé",
            fmt_num(opt_r["crystallization_yield_percent"], 2),
            "%",
            f"Écart vs base : {delta_y:+.2f} pts",
            accent="success",
        )
    with k2:
        delta_e = opt_r["evaporation_energy_kW"] - base_r["evaporation_energy_kW"]
        render_kpi_card(
            "Énergie évaporation",
            fmt_num(opt_r["evaporation_energy_kW"], 2),
            "kW",
            f"Écart vs base : {delta_e:+.2f} kW",
            accent="gold",
        )
    with k3:
        render_kpi_card(
            "MS optimale évap.",
            fmt_num(opt_p["evap_dry_matter"] * 100.0, 2),
            "%",
            f"MS OI optimale : {opt_p['ro_dry_matter']*100:.2f} %",
            accent="navy",
        )
    with k4:
        render_kpi_card(
            "P / T_evap / T_crist",
            f"{opt_p['evap_pressure']:.1f} kPa",
            "",
            f"{opt_p['evap_temperature']:.1f} °C | T_fin = {opt_p['crystallization_temperatures'][-1]:.1f} °C",
            accent="navy",
        )

    comp_df = pd.DataFrame(
        [
            {"Paramètre / Indicateur": "MS sortie OI (%)", "Avant (actuel)": round(base_params["ro_dry_matter"] * 100, 2), "Après (SLSQP)": round(opt_p["ro_dry_matter"] * 100, 2)},
            {"Paramètre / Indicateur": "MS sortie évaporateur (%)", "Avant (actuel)": round(base_params["evap_dry_matter"] * 100, 2), "Après (SLSQP)": round(opt_p["evap_dry_matter"] * 100, 2)},
            {"Paramètre / Indicateur": "Pression évaporateur (kPa)", "Avant (actuel)": round(base_params["evap_pressure"], 2), "Après (SLSQP)": round(opt_p["evap_pressure"], 2)},
            {"Paramètre / Indicateur": "Température évaporateur (°C)", "Avant (actuel)": round(base_params["evap_temperature"], 2), "Après (SLSQP)": round(opt_p["evap_temperature"], 2)},
            {"Paramètre / Indicateur": "Température finale crist. (°C)", "Avant (actuel)": round(base_params["crystallization_temperatures"][-1], 2), "Après (SLSQP)": round(opt_p["crystallization_temperatures"][-1], 2)},
            {"Paramètre / Indicateur": "Eau évaporée (kg/h)", "Avant (actuel)": round(base_r["evaporated_water_kg_h"], 2), "Après (SLSQP)": round(opt_r["evaporated_water_kg_h"], 2)},
            {"Paramètre / Indicateur": "Lactose cristallisé anhydre (kg/h)", "Avant (actuel)": round(base_r["crystallized_lactose_kg_h"], 2), "Après (SLSQP)": round(opt_r["crystallized_lactose_kg_h"], 2)},
            {"Paramètre / Indicateur": "Rendement cristallisation (%)", "Avant (actuel)": round(base_r["crystallization_yield_percent"], 2), "Après (SLSQP)": round(opt_r["crystallization_yield_percent"], 2)},
            {"Paramètre / Indicateur": "Puissance évaporation (kW)", "Avant (actuel)": round(base_r["evaporation_energy_kW"], 2), "Après (SLSQP)": round(opt_r["evaporation_energy_kW"], 2)},
            {"Paramètre / Indicateur": "Produit sec final (kg/h)", "Avant (actuel)": round(base_r["dry_product_kg_h"], 2), "Après (SLSQP)": round(opt_r["dry_product_kg_h"], 2)},
        ]
    )
    st.markdown("#### Comparaison Avant / Après optimisation")
    st.dataframe(comp_df, width="stretch", hide_index=True)

    b_col1, b_col2 = st.columns(2)
    with b_col1:
        if st.button("Appliquer les paramètres optimaux au jumeau actif", type="primary", width="stretch"):
            set_active_params(opt_p)
            st.success("Paramètres optimaux appliqués.")
            st.rerun()
    with b_col2:
        if st.button("Enregistrer dans Scenario Lab", width="stretch"):
            scenarios = st.session_state.get("scenarios", [])
            name = f"SLSQP (wY={w_yield:.2f})"
            scenarios = [sc for sc in scenarios if sc["name"] != name]
            scenarios.append(create_scenario(name, opt_p))
            st.session_state["scenarios"] = scenarios
            st.success(f"Scénario « {name} » ajouté au Scenario Lab.")

# Courbes de sensibilité et compromis rendement / énergie
st.markdown("#### Analyses de sensibilité et compromis rendement / énergie")
s_col1, s_col2 = st.columns(2)

with s_col1:
    evap_dms = np.linspace(evap_range[0] / 100.0, evap_range[1] / 100.0, 22)
    ys, es = [], []
    for dm_val in evap_dms:
        p_tmp = deepcopy(base_params)
        p_tmp["evap_dry_matter"] = float(dm_val)
        sim_tmp = run_simulation(p_tmp)
        ys.append(sim_tmp["results"]["crystallization_yield_percent"])
        es.append(sim_tmp["results"]["evaporation_energy_kW"])

    fig_s1 = go.Figure()
    fig_s1.add_trace(go.Scatter(x=evap_dms * 100.0, y=ys, mode="lines+markers", name="Rendement cristallisation (%)", line=dict(color=NAVY, width=3)))
    fig_s1.add_trace(go.Scatter(x=evap_dms * 100.0, y=es, mode="lines+markers", name="Énergie évaporation (kW)", line=dict(color=GOLD, width=2.5), yaxis="y2"))
    fig_s1 = apply_scientific_layout(
        fig_s1,
        title="Sensibilité à la matière sèche en sortie d'évaporateur",
        xaxis_title="Matière sèche sortie évaporateur (%)",
        yaxis_title="Rendement cristallisation (%)",
        height=390,
    )
    style_secondary_yaxis(fig_s1, "Puissance évaporation (kW)", GOLD)
    render_chart_with_download(fig_s1, "opt_sensibilite_ms_evap", "opt_s1")

with s_col2:
    # Grille de compromis (MS évaporateur x T_finale)
    pareto_rows = []
    for dm_val in np.linspace(evap_range[0] / 100.0, evap_range[1] / 100.0, 8):
        for tf_val in np.linspace(tfin_range[0], tfin_range[1], 6):
            p_tmp = deepcopy(base_params)
            p_tmp["ro_dry_matter"] = opt_p["ro_dry_matter"]
            p_tmp["evap_dry_matter"] = float(dm_val)
            p_tmp["evap_pressure"] = opt_p["evap_pressure"]
            t_sat = calculate_water_saturation_temperature(opt_p["evap_pressure"])
            p_tmp["evap_temperature"] = round(min(t_sat + 2.0, 95.0), 2)
            p_tmp["crystallization_temperatures"] = [45.0, max(float(tf_val) + 8.0, 26.0), float(tf_val)]
            sim_tmp = run_simulation(p_tmp)
            pareto_rows.append(
                {
                    "MS_evap (%)": round(dm_val * 100, 1),
                    "T_finale (°C)": round(tf_val, 1),
                    "Énergie (kW)": sim_tmp["results"]["evaporation_energy_kW"],
                    "Rendement (%)": sim_tmp["results"]["crystallization_yield_percent"],
                }
            )
    df_pareto = pd.DataFrame(pareto_rows)
    fig_par = go.Figure()
    fig_par.add_trace(
        go.Scatter(
            x=df_pareto["Énergie (kW)"],
            y=df_pareto["Rendement (%)"],
            mode="markers",
            name="Points opératoires explorés",
            marker=dict(color=TEAL, size=8, opacity=0.75),
            text=[f"MS={r['MS_evap (%)']}% | T={r['T_finale (°C)']}°C" for _, r in df_pareto.iterrows()],
        )
    )
    fig_par.add_trace(
        go.Scatter(
            x=[base_r["evaporation_energy_kW"]],
            y=[base_r["crystallization_yield_percent"]],
            mode="markers",
            name="Base actuelle",
            marker=dict(color=RUST, size=13, symbol="diamond"),
        )
    )
    fig_par.add_trace(
        go.Scatter(
            x=[opt_r["evaporation_energy_kW"]],
            y=[opt_r["crystallization_yield_percent"]],
            mode="markers",
            name="Optimum SLSQP",
            marker=dict(color=GOLD, size=14, symbol="star", line=dict(color=NAVY, width=1.5)),
        )
    )
    fig_par = apply_scientific_layout(
        fig_par,
        title="Compromis rendement de cristallisation vs énergie d'évaporation",
        xaxis_title="Puissance d'évaporation (kW)",
        yaxis_title="Rendement de cristallisation (%)",
        height=390,
    )
    render_chart_with_download(fig_par, "opt_compromis_pareto", "opt_par")

render_export_toolbar(
    extra_sheets={"Comparaison_Opt": comp_df, "Grille_Compromis": df_pareto},
    prefix="optimisation_slsqp",
    key_prefix="opt_exp",
)
render_methodology_panel()
